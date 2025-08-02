#!/bin/bash

echo "🚀 Pushing Video Ingest API to GitHub..."
echo ""

# Get current branch
CURRENT_BRANCH=$(git branch --show-current)
echo "📍 Current branch: $CURRENT_BRANCH"
echo ""

# Check if repository exists on GitHub
echo "📋 Instructions:"
echo "1. Go to: https://github.com/new"
echo "2. Repository name: video-ingest-api"
echo "3. Description: 🎥 Comprehensive video management platform with file upload, processing, and background task management built with FastAPI, Celery, and modern Python technologies."
echo "4. Visibility: Public"
echo "5. Don't initialize with README, .gitignore, or license (we already have them)"
echo "6. Click 'Create repository'"
echo ""

read -p "Have you created the repository on GitHub? (y/n): " -n 1 -r
echo ""

if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🔄 Pushing $CURRENT_BRANCH branch to GitHub..."

    # Push current branch to GitHub
    git push -u origin $CURRENT_BRANCH
    
    if [ $? -eq 0 ]; then
        echo ""
        echo "🎉 Successfully pushed $CURRENT_BRANCH branch to GitHub!"
        echo ""
        echo "📍 Your repository is now available at:"
        echo "   https://github.com/edstarey/video-ingest-api"
        echo ""
        echo "🔗 Quick links:"
        echo "   • Repository: https://github.com/edstarey/video-ingest-api"
        echo "   • Branch: https://github.com/edstarey/video-ingest-api/tree/$CURRENT_BRANCH"
        echo "   • Clone URL: git clone https://github.com/edstarey/video-ingest-api.git"
        echo "   • Issues: https://github.com/edstarey/video-ingest-api/issues"
        echo "   • Actions: https://github.com/edstarey/video-ingest-api/actions"
        echo ""
        echo "🌿 Git Flow Setup:"
        echo "   • develop branch: Active development (current)"
        echo "   • main branch: Stable releases"
        echo "   • To create main branch: git checkout main && git push -u origin main"
        echo ""
        echo "✨ Next steps:"
        echo "   • Add repository topics/tags for discoverability"
        echo "   • Set up branch protection rules for main and develop"
        echo "   • Configure GitHub Actions for CI/CD"
        echo "   • Create pull request template"
        echo "   • Add collaborators if needed"
    else
        echo ""
        echo "❌ Failed to push $CURRENT_BRANCH branch to GitHub."
        echo "   Make sure you've created the repository and have the correct permissions."
        echo ""
        echo "🔧 Troubleshooting:"
        echo "   • Check if the repository exists: https://github.com/edstarey/video-ingest-api"
        echo "   • Verify your GitHub authentication"
        echo "   • Try: git remote -v (to check remote URL)"
        echo "   • Current branch: $CURRENT_BRANCH"
    fi
else
    echo ""
    echo "ℹ️  Please create the repository on GitHub first, then run this script again."
    echo "   Or manually run: git push -u origin $CURRENT_BRANCH"
fi
