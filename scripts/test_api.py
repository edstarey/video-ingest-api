#!/usr/bin/env python3
"""Simple script to test the Video Ingest API."""

import json
import requests
import sys
from typing import Optional

API_BASE = "http://localhost:8000/api/v1"


def make_request(method: str, endpoint: str, data: Optional[dict] = None, headers: Optional[dict] = None) -> dict:
    """Make an API request and return the response."""
    url = f"{API_BASE}{endpoint}"
    
    try:
        if method.upper() == "GET":
            response = requests.get(url, headers=headers)
        elif method.upper() == "POST":
            response = requests.post(url, json=data, headers=headers)
        else:
            raise ValueError(f"Unsupported method: {method}")
        
        print(f"{method.upper()} {endpoint} -> {response.status_code}")
        
        if response.status_code >= 400:
            print(f"Error: {response.text}")
            return {"error": response.text}
        
        return response.json()
    
    except requests.exceptions.ConnectionError:
        print("❌ Error: Could not connect to API. Is it running on http://localhost:8000?")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}")
        return {"error": str(e)}


def test_api():
    """Test the Video Ingest API."""
    print("🚀 Testing Video Ingest API")
    print("=" * 50)
    
    # 1. Health Check
    print("\n1. 🏥 Health Check")
    health = make_request("GET", "/health/database")
    if health.get("status") == "healthy":
        print("✅ API is healthy!")
    else:
        print("❌ API health check failed")
        return
    
    # 2. Register a user
    print("\n2. 👤 Register User")
    user_data = {
        "email": "demo@example.com",
        "username": "demouser",
        "password": "DemoPassword123",
        "full_name": "Demo User",
        "bio": "This is a demo user for testing"
    }
    
    register_response = make_request("POST", "/auth/register", user_data)
    if "error" in register_response:
        if "already exists" in register_response["error"]:
            print("ℹ️  User already exists, continuing...")
        else:
            print("❌ Registration failed")
            return
    else:
        print("✅ User registered successfully!")
    
    # 3. Login
    print("\n3. 🔐 Login")
    login_data = {
        "email": "demo@example.com",
        "password": "DemoPassword123"
    }
    
    login_response = make_request("POST", "/auth/login", login_data)
    if "access_token" not in login_response:
        print("❌ Login failed")
        return
    
    access_token = login_response["access_token"]
    print("✅ Login successful!")
    
    # Headers for authenticated requests
    auth_headers = {"Authorization": f"Bearer {access_token}"}
    
    # 4. Get current user
    print("\n4. 👤 Get Current User")
    user_info = make_request("GET", "/auth/me", headers=auth_headers)
    if "email" in user_info:
        print(f"✅ Current user: {user_info['full_name']} ({user_info['email']})")
    else:
        print("❌ Failed to get user info")
    
    # 5. Create a video
    print("\n5. 🎥 Create Video")
    video_data = {
        "title": "Demo Video",
        "description": "This is a demo video for testing the API",
        "filename": "demo-video.mp4",
        "file_size": 10485760,  # 10MB
        "mime_type": "video/mp4",
        "visibility": "public"
    }
    
    video_response = make_request("POST", "/videos/", video_data, auth_headers)
    if "id" in video_response:
        video_id = video_response["id"]
        print(f"✅ Video created with ID: {video_id}")
    else:
        print("❌ Failed to create video")
        return
    
    # 6. List videos
    print("\n6. 📋 List Videos")
    videos_response = make_request("GET", "/videos/", headers=auth_headers)
    if "items" in videos_response:
        video_count = len(videos_response["items"])
        print(f"✅ Found {video_count} videos")
        
        if video_count > 0:
            first_video = videos_response["items"][0]
            print(f"   First video: {first_video['title']}")
    else:
        print("❌ Failed to list videos")
    
    # 7. Get video details
    print("\n7. 🎬 Get Video Details")
    video_details = make_request("GET", f"/videos/{video_id}", headers=auth_headers)
    if "title" in video_details:
        print(f"✅ Video details: {video_details['title']}")
        print(f"   Status: {video_details['status']}")
        print(f"   Visibility: {video_details['visibility']}")
    else:
        print("❌ Failed to get video details")
    
    # 8. List users (admin only - will fail for regular user)
    print("\n8. 👥 List Users (Admin Only)")
    users_response = make_request("GET", "/users/", headers=auth_headers)
    if "error" in users_response:
        print("ℹ️  Access denied (expected for non-admin user)")
    else:
        print("✅ Users listed (you have admin access!)")
    
    # 9. Test task monitoring (admin only - will fail for regular user)
    print("\n9. 📊 Task System Health (Admin Only)")
    task_health = make_request("GET", "/tasks/health", headers=auth_headers)
    if "error" in task_health:
        print("ℹ️  Access denied (expected for non-admin user)")
    else:
        print("✅ Task system health checked!")
    
    print("\n" + "=" * 50)
    print("🎉 API Test Complete!")
    print("\n📚 Next steps:")
    print("   • Visit http://localhost:8000/docs for interactive API docs")
    print("   • Try creating more users and videos")
    print("   • Explore the full API documentation")
    
    if "simple mode" in str(health):
        print("\n💡 You're running in simple mode.")
        print("   For full features (file uploads, background processing):")
        print("   Run: docker-compose -f docker-compose.dev.yml up")


if __name__ == "__main__":
    test_api()
