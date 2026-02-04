#!/bin/bash
# youtube-watcher - Main script

set -e

# Load config
CONFIG_FILE="$(dirname "$0")/config.json"

# Main function
main() {
    echo "🛠️ Running youtube-watcher..."
    
    # Your code here
    echo "Input: $@"
    
    echo "✅ Done!"
}

main "$@"
