#!/bin/sh
# Fausse sonde des travaux pratiques. Sur un vrai serveur : exec systemctl is-active "$1"
case "$1" in
  web) echo active ;;
  base) echo failed; exit 3 ;;
  file) sleep 30 ;;
  *) echo inactive; exit 3 ;;
esac
