# shellcheck shell=bash
# The server, built for a PC by its own Makefile.pc, and its page in a browser, with homebrew its repository describes.
# packages: make gcc pkg-config python3 libmicrohttpd-dev xvfb xdotool imagemagick
make --quiet -f Makefile.pc
sudo mkdir -p /data/homebrew
sudo cp -R homebrew/FFplay homebrew/ScummVM homebrew/Transmission /data/homebrew/
./websrv.pc > "$HOME/server.log" 2>&1 &
server=$!
browser=$(command -v google-chrome || command -v chromium || echo /opt/pw-browsers/chromium)
start 8 "$browser" --no-sandbox --no-first-run --disable-gpu --disable-infobars --test-type --kiosk --window-position=0,0 --window-size=1280,720 \
  --user-data-dir="$HOME/browser" http://localhost:8080/
keys Right
snap 1
stop
kill "$server"
