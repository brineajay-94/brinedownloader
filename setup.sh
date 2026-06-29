#!/usr/bin/env bash
DIR="$(cd "$(dirname "$0")" && pwd)"
chmod +x "$DIR/brineajay"

# Symlink into a directory that's always on PATH
if [ -d "$PREFIX/bin" ]; then
  # Termux
  ln -sf "$DIR/brineajay" "$PREFIX/bin/brineajay"
  echo "[OK] Symlinked to $PREFIX/bin/brineajay"
elif [ -d "/usr/local/bin" ]; then
  # Linux/macOS
  sudo ln -sf "$DIR/brineajay" /usr/local/bin/brineajay
  echo "[OK] Symlinked to /usr/local/bin/brineajay"
else
  # Fallback: add to PATH via shell config
  for rc in "$HOME/.bashrc" "$HOME/.zshrc" "$HOME/.bash_profile"; do
    if [ -f "$rc" ] && ! grep -q "brinedownloader" "$rc" 2>/dev/null; then
      echo "export PATH=\"\$PATH:$DIR\"" >> "$rc"
      echo "[OK] Added to PATH in $rc"
      echo "Run: source $rc"
      break
    fi
  done
fi

echo ""
echo "[OK] Setup complete. Type 'brineajay' to start."
