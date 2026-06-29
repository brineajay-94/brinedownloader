#!/usr/bin/env bash
DIR="$(cd "$(dirname "$0")" && pwd)"
chmod +x "$DIR/brineajay"

# Add to PATH via shell config
SHELL_CONFIG=""
if [ -f "$HOME/.bashrc" ]; then SHELL_CONFIG="$HOME/.bashrc"
elif [ -f "$HOME/.zshrc" ]; then SHELL_CONFIG="$HOME/.zshrc"
elif [ -f "$HOME/.bash_profile" ]; then SHELL_CONFIG="$HOME/.bash_profile"
fi

if [ -n "$SHELL_CONFIG" ]; then
  if ! grep -q "brinedownloader" "$SHELL_CONFIG" 2>/dev/null; then
    echo "export PATH=\"\$PATH:$DIR\"" >> "$SHELL_CONFIG"
    echo "Added to PATH in $SHELL_CONFIG"
    echo "Run: source $SHELL_CONFIG"
  else
    echo "Already in PATH"
  fi
else
  echo "Could not find shell config. Add this to your shell rc:"
  echo "  export PATH=\"\$PATH:$DIR\""
fi

echo ""
echo "Setup complete. Run 'brineajay' from anywhere."
