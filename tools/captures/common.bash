# shellcheck shell=bash
# What the recipes share (tools/capture.py sources it before each).

# drawn: whether the screen shows more than one flat colour.
drawn() {
  [ "$(import -silent -window root png:- | convert - -colorspace Gray -format '%[fx:standard_deviation>0.02]' info:)" = 1 ]
}

# start <seconds> <command...>: a program in the background, given that time to draw, and up to a minute more while
# the screen is empty; stopped by `stop`.
start() {
  local wait=$1; shift
  "$@" > "$HOME/program.log" 2>&1 &
  program=$!
  sleep "$wait"
  kill -0 "$program" 2>/dev/null || { tail -n 20 "$HOME/program.log"; echo "the program stopped by itself"; return 1; }
  for _ in {1..30}; do
    if drawn; then sleep 2; return; fi
    sleep 2
  done
  tail -n 20 "$HOME/program.log"; echo "the screen is still empty"; return 1
}

stop() {
  kill "$program" 2>/dev/null || true
  wait "$program" 2>/dev/null || true
}

# keys <key...>: pressed one after the other in the only window. There is no window manager to give it the focus.
keys() {
  xdotool windowfocus "$(xdotool search --onlyvisible --name '.+' | tail -n 1)"
  local key
  for key in "$@"; do sleep 0.4; xdotool key --delay 150 "$key"; done
  sleep 1.2
}

# snap <n>: the whole screen, in $OUT/<n>.png.
snap() { import -silent -window root "$OUT/$1.png"; }
