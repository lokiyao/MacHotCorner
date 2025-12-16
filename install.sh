#!/bin/bash

# Configuration
PLIST_NAME="com.lokiyao.hotcorner.plist"
PLIST_SRC="$(pwd)/$PLIST_NAME"
DEST_DIR="$HOME/Library/LaunchAgents"
DEST_PATH="$DEST_DIR/$PLIST_NAME"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}Installing MacHotCorner...${NC}"

# 1. Dependency Check
echo "Checking dependencies..."
if ! python3 -c "import Quartz" &> /dev/null; then
    echo -e "${YELLOW}Missing Python dependencies. Installing...${NC}"
    pip3 install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo -e "${RED}Failed to install dependencies. Please run 'pip3 install -r requirements.txt' manually.${NC}"
        exit 1
    fi
else
    echo -e "${GREEN}Dependencies found.${NC}"
fi

# 2. Setup Alias
echo "Setting up 'hotcorner' alias..."
SHELL_RC="$HOME/.zshrc"
ALIAS_CMD="alias hotcorner=\"python3 $(pwd)/interactive_menu.py\""

if ! grep -q "alias hotcorner" "$SHELL_RC"; then
    echo "$ALIAS_CMD" >> "$SHELL_RC"
    echo -e "${GREEN}Alias added to $SHELL_RC${NC}"
    echo -e "${YELLOW}Please run 'source $SHELL_RC' or open a new terminal to use the 'hotcorner' command.${NC}"
else
    echo "Alias already exists."
fi

# 3. Install Launch Agent
# Ensure destination directory exists
if [ ! -d "$DEST_DIR" ]; then
    mkdir -p "$DEST_DIR"
fi

# Copy plist
echo "Copying config..."
# We must update the plist content to point to THIS directory if the user just downloaded it
# For now, we assume the plist in this repo has a placeholder or the user runs it from where it lives.
# Actually, let's auto-update the plist path using sed to be safe for any user.
PWD_PATH=$(pwd | sed 's/\//\\\//g')
sed -i '' "s/\/Users\/lokiyao\/.gemini\/antigravity\/scratch\/hot_corner_tool/$PWD_PATH/g" "$PLIST_NAME"

cp "$PLIST_SRC" "$DEST_PATH"

# Unload if already loaded
launchctl unload "$DEST_PATH" 2>/dev/null

# Load the agent
launchctl load "$DEST_PATH"

if [ $? -eq 0 ]; then
    echo -e "${GREEN}Installation Complete!${NC}"
    echo "Run 'hotcorner' to configure."
else
    echo -e "${RED}Failed to load Launch Agent.${NC}"
    exit 1
fi
