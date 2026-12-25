#!/usr/bin/env bash
# Un cluster K3s dans une machine virtuelle ordinaire : ni administrateur, ni conteneur privilégié. Tout écoute sur 127.0.0.1.
#   ./cluster.sh creer | attendre | arreter | detruire | kubectl … | ssh …
# Réglages : DOSSIER, MEMOIRE (Mio), COEURS, PORT_SSH, PORT_API, PORT_WEB
set -euo pipefail
DOSSIER=${DOSSIER:-$HOME/.cache/cursus-k3s}; MEMOIRE=${MEMOIRE:-6144}; COEURS=${COEURS:-4}
PORT_SSH=${PORT_SSH:-8150}; PORT_API=${PORT_API:-8151}; PORT_WEB=${PORT_WEB:-8152}
K3S=v1.37.4+k3s1
IMAGE=debian-13-genericcloud-amd64.qcow2
SOURCE=https://cloud.debian.org/images/cloud/trixie/latest
export KUBECONFIG=$DOSSIER/kubeconfig
SSH=(ssh -q -i "$DOSSIER/cle" -p "$PORT_SSH" -o StrictHostKeyChecking=accept-new -o UserKnownHostsFile="$DOSSIER/known_hosts" -o ConnectTimeout=5 atelier@127.0.0.1)

vivante() { [ -f "$DOSSIER/pid" ] && kill -0 "$(cat "$DOSSIER/pid")" 2>/dev/null && grep -qa cursus-k3s "/proc/$(cat "$DOSSIER/pid")/cmdline"; }

telecharger() {
  mkdir -p "$DOSSIER"; cd "$DOSSIER"
  [ -f "$IMAGE" ] && return
  curl -fL --progress-bar -o "$IMAGE.partiel" "$SOURCE/$IMAGE"
  attendu=$(curl -fsSL "$SOURCE/SHA512SUMS" | awk -v f="$IMAGE" '$2 == f {print $1}')
  echo "$attendu  $IMAGE.partiel" | sha512sum -c --quiet || { rm -f "$IMAGE.partiel"; echo "empreinte fausse : image refusée"; exit 1; }
  mv "$IMAGE.partiel" "$IMAGE"
}

graine() {                                                      # Ce que la machine apprend à son premier démarrage.
  [ -f cle ] || ssh-keygen -q -t ed25519 -N "" -C atelier -f cle
  mkdir -p graine; printf 'instance-id: cursus-%s\nlocal-hostname: k3s\n' "$(date +%s)" > graine/meta-data
  cat > graine/user-data <<CONFIG
#cloud-config
users:
  - name: atelier
    sudo: "ALL=(ALL) NOPASSWD:ALL"
    shell: /bin/bash
    ssh_authorized_keys: ["$(cat cle.pub)"]
runcmd:
  - [sh, -c, "curl -sfL https://get.k3s.io | INSTALL_K3S_VERSION='$K3S' sh -s - --tls-san 127.0.0.1 --write-kubeconfig-mode 0644 --secrets-encryption"]
CONFIG
  genisoimage -quiet -output graine.iso -volid cidata -joliet -rock graine/user-data graine/meta-data
}

demarrer() {
  cd "$DOSSIER"; vivante && return
  nice qemu-system-x86_64 -name cursus-k3s -machine q35,accel=kvm -cpu host -smp "$COEURS" -m "$MEMOIRE" -display none -serial file:console.log \
    -drive file=disque.qcow2,if=virtio,discard=unmap -drive file=graine.iso,if=virtio,format=raw,readonly=on \
    -nic "user,model=virtio-net-pci,hostfwd=tcp:127.0.0.1:$PORT_SSH-:22,hostfwd=tcp:127.0.0.1:$PORT_API-:6443,hostfwd=tcp:127.0.0.1:$PORT_WEB-:80" \
    -daemonize -pidfile pid
}

attendre() {
  for _ in $(seq 150); do
    if "${SSH[@]}" "sudo k3s kubectl get node 2>/dev/null | grep -q ' Ready '" 2>/dev/null; then
      "${SSH[@]}" cat /etc/rancher/k3s/k3s.yaml | sed "s/127.0.0.1:6443/127.0.0.1:$PORT_API/" > "$KUBECONFIG"; chmod 600 "$KUBECONFIG"
      kubectl get nodes; return
    fi; sleep 2
  done; echo "le cluster ne répond pas : lisez $DOSSIER/console.log"; exit 1
}

case "${1:-}" in
  creer) telecharger; cd "$DOSSIER"; [ -f disque.qcow2 ] || { graine; qemu-img create -q -f qcow2 -b "$IMAGE" -F qcow2 disque.qcow2 24G; rm -f known_hosts; }; demarrer; attendre;;
  attendre) attendre;;
  arreter) vivante && "${SSH[@]}" sudo poweroff || true; for _ in $(seq 30); do vivante || break; sleep 1; done; vivante && echo "encore allumée" || echo "arrêtée";;
  detruire) vivante && { kill "$(cat "$DOSSIER/pid")"; sleep 2; }; rm -f "$DOSSIER"/{disque.qcow2,graine.iso,pid,kubeconfig,known_hosts}; echo "détruite : l'image de base est gardée";;
  kubectl) shift; kubectl "$@";;
  ssh) shift; "${SSH[@]}" "$@";;
  *) sed -n '2,4p' "$0"; exit 1;;
esac
