#!/data/data/com.termux/files/usr/bin/bash
# termux-access.sh - one-shot setup that lets the PC reach this phone.
#
# Paste the block from README below into Termux (or run: bash termux-access.sh).
# It installs openssh + python, authorizes this PC's key, and starts sshd on 8022.
#
# What the PC can then do (Termux user privileges, no root):
#   ssh  -i key -p 8022 <user>@<phone-ip> "ls -l /sdcard"
#   scp  -i key -P 8022 <user>@<phone-ip>:/sdcard/file.zip .
#   sftp -i key -P 8022 <user>@<phone-ip>
#   ssh  -i key -p 8022 <user>@<phone-ip> "python -m http.server 8000"
#
# What it can NOT do: read other apps' logs, control adb/wireless debugging,
# touch /data/data of other apps. Those need root or real adb.
#
# Revoke: rm ~/.ssh/authorized_keys   (delete the key line) and pkill sshd

set -u

PUBKEY='ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIKj9Ozz9aJD4Ck+aaUJA+oQiAbHGliCabgIy5+oAKWN0 opencode-pc'

echo "[1/5] package lists"
pkg update -y >/dev/null 2>&1 || true

echo "[2/5] installing openssh, python, unzip, iproute2"
pkg install -y openssh python unzip iproute2

echo "[3/5] shared storage permission (tap Allow)"
termux-setup-storage 2>/dev/null || true

echo "[4/5] authorizing this PC"
mkdir -p "$HOME/.ssh"
chmod 700 "$HOME/.ssh"
touch "$HOME/.ssh/authorized_keys"
chmod 600 "$HOME/.ssh/authorized_keys"
if ! grep -qF "opencode-pc" "$HOME/.ssh/authorized_keys"; then
    echo "$PUBKEY" >> "$HOME/.ssh/authorized_keys"
fi

echo "[5/5] starting sshd"
pkill sshd 2>/dev/null || true
sshd
sleep 1

echo
echo "===== READY ====="
echo "user: $(whoami)"
echo "port: 8022"
ip -4 addr show 2>/dev/null | awk '/inet /{print "ip:   " $2}'
echo "================="
echo
echo "If SSH does not connect, fallback file server:"
echo "  cd /sdcard && python -m http.server 8000"
