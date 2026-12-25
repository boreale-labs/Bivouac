# shellcheck shell=bash
# What the recipes share (tools/capture.py sources it before each).

# start <seconds> <command...>: a program in the background, given time to draw; stopped by `stop`.
start() {
  local wait=$1; shift
  "$@" > "$HOME/program.log" 2>&1 &
  program=$!
  sleep "$wait"
  kill -0 "$program" 2>/dev/null || { tail -n 20 "$HOME/program.log"; echo "the program stopped by itself"; return 1; }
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
