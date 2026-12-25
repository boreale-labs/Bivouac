# shellcheck shell=bash
# The menu, built for a PC by its own Makefile, over the .nro files of a few sheets of Bivouac. Not run: only listed.
# packages: make gcc pkg-config zip curl jq libsdl2-dev libphysfs-dev libconfig-dev libturbojpeg0-dev libpng-dev libfreetype-dev zlib1g-dev fonts-inter xvfb imagemagick
git clone --quiet --depth 1 --branch v4.10.0 https://github.com/switchbrew/libnx "$HOME/devkitpro/libnx"
ln -s nx/include "$HOME/devkitpro/libnx/include"
mkdir -p romfs
zip -qrj romfs/assets.zip assets
DEVKITPRO=$HOME/devkitpro make --quiet -f Makefile.pc APP_VERSION="${VERSION#v}" EXTRA_LDFLAGS="-lz -lm"
card=/sdmc                       # What the menu writes at its foot
sudo install -d -o "$(id -u)" "$card" "$card/switch" "$card/fonts"
cp -R romfs "$card/"
font=$(fc-match --format='%{file}' Inter:style=Regular)
for face in 0 1; do cp "$font" "$card/fonts/$face.ttf"; done
curl -fsSL -o "$HOME/index.json" https://raw.githubusercontent.com/boreale-labs/Bivouac/data/index.json
for app in goldleaf checkpoint ftpd moonlight-switch nxthemes-installer; do
  url=$(jq -r --arg id "$app" '.apps[] | select(.id == $id) | .files[0].url | select(endswith(".nro"))' "$HOME/index.json")
  [ -z "$url" ] || curl -fsSL -o "$card/switch/$app.nro" "$url"
done
cp test "$HOME/hbmenu"
cd "$card" || exit
start 5 "$HOME/hbmenu"
snap 1
stop
