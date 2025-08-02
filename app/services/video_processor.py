"""Video processing service using FFmpeg."""

from __future__ import annotations

import json
import logging
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Optional, Tuple

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class VideoProcessor:
    """Service for video processing operations."""

    def __init__(self):
        """Initialize video processor."""
        self.ffmpeg_path = settings.ffmpeg_path or "ffmpeg"
        self.ffprobe_path = settings.ffprobe_path or "ffprobe"
        
        # Verify FFmpeg installation
        if not self._check_ffmpeg():
            logger.warning("FFmpeg not found in PATH")

    def _check_ffmpeg(self) -> bool:
        """Check if FFmpeg is available."""
        try:
            subprocess.run(
                [self.ffmpeg_path, "-version"],
                capture_output=True,
                check=True,
                timeout=10,
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
            return False

    def extract_metadata(self, video_path: str) -> Optional[dict[str, Any]]:
        """Extract video metadata using FFprobe."""
        try:
            cmd = [
                self.ffprobe_path,
                "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                "-show_streams",
                video_path,
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
                timeout=30,
            )
            
            metadata = json.loads(result.stdout)
            return self._parse_metadata(metadata)
            
        except (subprocess.CalledProcessError, json.JSONDecodeError, subprocess.TimeoutExpired) as e:
            logger.error(f"Error extracting metadata: {e}")
            return None

    def _parse_metadata(self, raw_metadata: dict[str, Any]) -> dict[str, Any]:
        """Parse raw FFprobe metadata into structured format."""
        video_stream = None
        audio_stream = None
        
        # Find video and audio streams
        for stream in raw_metadata.get("streams", []):
            if stream.get("codec_type") == "video" and not video_stream:
                video_stream = stream
            elif stream.get("codec_type") == "audio" and not audio_stream:
                audio_stream = stream
        
        format_info = raw_metadata.get("format", {})
        
        metadata = {
            "duration": float(format_info.get("duration", 0)),
            "size": int(format_info.get("size", 0)),
            "bitrate": int(format_info.get("bit_rate", 0)),
            "format_name": format_info.get("format_name"),
        }
        
        if video_stream:
            metadata.update({
                "width": int(video_stream.get("width", 0)),
                "height": int(video_stream.get("height", 0)),
                "codec": video_stream.get("codec_name"),
                "frame_rate": self._parse_frame_rate(video_stream.get("r_frame_rate")),
                "pixel_format": video_stream.get("pix_fmt"),
            })
        
        if audio_stream:
            metadata.update({
                "audio_codec": audio_stream.get("codec_name"),
                "audio_channels": int(audio_stream.get("channels", 0)),
                "audio_sample_rate": int(audio_stream.get("sample_rate", 0)),
            })
        
        return metadata

    def _parse_frame_rate(self, frame_rate_str: Optional[str]) -> float:
        """Parse frame rate string to float."""
        if not frame_rate_str or frame_rate_str == "0/0":
            return 0.0
        
        try:
            if "/" in frame_rate_str:
                num, den = frame_rate_str.split("/")
                return float(num) / float(den)
            return float(frame_rate_str)
        except (ValueError, ZeroDivisionError):
            return 0.0

    def generate_thumbnail(
        self,
        video_path: str,
        output_path: str,
        timestamp: str = "00:00:01",
        width: int = 320,
        height: int = 240,
    ) -> bool:
        """Generate a thumbnail from video."""
        try:
            cmd = [
                self.ffmpeg_path,
                "-i", video_path,
                "-ss", timestamp,
                "-vframes", "1",
                "-vf", f"scale={width}:{height}",
                "-y",  # Overwrite output file
                output_path,
            ]
            
            subprocess.run(
                cmd,
                capture_output=True,
                check=True,
                timeout=60,
            )
            
            return os.path.exists(output_path)
            
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
            logger.error(f"Error generating thumbnail: {e}")
            return False

    def transcode_video(
        self,
        input_path: str,
        output_path: str,
        preset: str = "medium",
        quality: str = "720p",
        progress_callback: Optional[callable] = None,
    ) -> bool:
        """Transcode video to different quality/format."""
        try:
            # Quality presets
            quality_settings = {
                "480p": {"width": 854, "height": 480, "bitrate": "1000k"},
                "720p": {"width": 1280, "height": 720, "bitrate": "2500k"},
                "1080p": {"width": 1920, "height": 1080, "bitrate": "5000k"},
            }
            
            settings_dict = quality_settings.get(quality, quality_settings["720p"])
            
            cmd = [
                self.ffmpeg_path,
                "-i", input_path,
                "-c:v", "libx264",
                "-preset", preset,
                "-crf", "23",
                "-vf", f"scale={settings_dict['width']}:{settings_dict['height']}",
                "-b:v", settings_dict["bitrate"],
                "-c:a", "aac",
                "-b:a", "128k",
                "-movflags", "+faststart",  # Optimize for web streaming
                "-y",
                output_path,
            ]
            
            if progress_callback:
                return self._run_with_progress(cmd, progress_callback)
            else:
                subprocess.run(
                    cmd,
                    capture_output=True,
                    check=True,
                    timeout=3600,  # 1 hour timeout
                )
                return os.path.exists(output_path)
                
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
            logger.error(f"Error transcoding video: {e}")
            return False

    def _run_with_progress(self, cmd: list[str], progress_callback: callable) -> bool:
        """Run FFmpeg command with progress tracking."""
        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
            )
            
            # Parse FFmpeg output for progress
            while True:
                output = process.stderr.readline()
                if output == "" and process.poll() is not None:
                    break
                
                if output and "time=" in output:
                    # Extract time information for progress
                    try:
                        time_str = output.split("time=")[1].split()[0]
                        progress_callback(time_str)
                    except (IndexError, ValueError):
                        pass
            
            return_code = process.poll()
            return return_code == 0
            
        except Exception as e:
            logger.error(f"Error running FFmpeg with progress: {e}")
            return False

    def validate_video_file(self, video_path: str) -> Tuple[bool, Optional[str]]:
        """Validate if file is a valid video."""
        if not os.path.exists(video_path):
            return False, "File does not exist"
        
        metadata = self.extract_metadata(video_path)
        if not metadata:
            return False, "Could not extract video metadata"
        
        if metadata.get("duration", 0) <= 0:
            return False, "Invalid video duration"
        
        if not metadata.get("width") or not metadata.get("height"):
            return False, "No video stream found"
        
        return True, None

    def get_video_info(self, video_path: str) -> Optional[dict[str, Any]]:
        """Get comprehensive video information."""
        metadata = self.extract_metadata(video_path)
        if not metadata:
            return None
        
        # Add file size
        try:
            file_size = os.path.getsize(video_path)
            metadata["file_size"] = file_size
        except OSError:
            metadata["file_size"] = 0
        
        # Calculate aspect ratio
        width = metadata.get("width", 0)
        height = metadata.get("height", 0)
        if width and height:
            metadata["aspect_ratio"] = round(width / height, 2)
        
        # Format duration
        duration = metadata.get("duration", 0)
        if duration:
            metadata["duration_formatted"] = self._format_duration(duration)
        
        return metadata

    def _format_duration(self, seconds: float) -> str:
        """Format duration in seconds to HH:MM:SS."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes:02d}:{secs:02d}"


# Global video processor instance
video_processor = VideoProcessor()
