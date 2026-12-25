"""Fabrique les données du chapitre : des lignes de journal, et la fiche que la maison attend.

    python3 fabriquer.py

  entrainement.jsonl  600 lignes, cinq tournures par code
  varie.jsonl         600 lignes aussi, et onze tournures par code
  grand.jsonl         2 400 lignes, et les mêmes onze tournures
  repetitif.jsonl     600 lignes encore, et deux tournures seulement
  facile.jsonl        validation trompeuse : les tournures de l'entraînement, d'autres noms tirés au sort
  validation.jsonl    validation honnête : trois tournures par code, jamais vues
  test.jsonl          trois tournures, des machines et des noms jamais vus. À n'ouvrir qu'une fois
  brut.jsonl          ce que l'on reçoit vraiment : à trier dans l'atelier
  ailleurs*.jsonl     des lignes qu'aucun code ne couvre
"""
import json
import pathlib
import random

ICI = pathlib.Path(__file__).resolve().parent
CODES = {
    "S1": "filesystem full, no space left", "S2": "disk hardware or I/O error", "R1": "DNS name resolution failure",
    "R2": "network link down", "R3": "remote connection timeout", "A1": "failed login, SSH refused",
    "A2": "sudo denied to a user", "P1": "process killed, out of memory", "P2": "service crashed or failed",
    "C1": "TLS certificate expired or about to expire", "B1": "backup failed", "N0": "routine message, nothing to do"}

# Pour chaque code : d'abord les tournures d'entraînement, ensuite celles du test. {c} est la cible à recopier.
LIGNES = {
    "S1": (["kernel: EXT4-fs warning: no space left on device, mount {c}", "df-check: {c} is at 100% capacity", "postgres: could not write to file: No space left on device ({c})",
            "rsyslogd: write to {c} failed: disk full", "monitor: partition {c} full, 0 bytes available", "docker: write {c}: no space left on device"],
           ["systemd-journald: Failed to write entry on {c}: No space left on device", "nagios: DISK CRITICAL - free space: {c} 0 MB (0%)", "cron: cannot create temp file under {c}, filesystem is full"]),
    "S2": (["kernel: blk_update_request: I/O error, dev {c}, sector 2048", "smartd: Device: {c}, 8 currently unreadable sectors", "kernel: Buffer I/O error on device {c}, logical block 12",
            "mdadm: disk failure on {c}, disabling device", "smartd: {c} SMART health check FAILED", "kernel: {c}: medium error, unrecovered read error"],
           ["kernel: critical medium error, dev {c}, sector 90112", "smartd: Device: {c}, FAILED SMART self-check. BACK UP DATA NOW", "raid-check: member {c} marked faulty after read errors"]),
    "R1": (["curl: could not resolve host: {c}", "app: getaddrinfo ENOTFOUND {c}", "postfix: Host or domain name not found. Name service error for {c}",
            "systemd-resolved: DNS lookup failed for {c}", "apt: Temporary failure resolving '{c}'", "nginx: host not found in upstream {c}"],
           ["ntpd: name resolution of {c} failed: Temporary failure in name resolution", "java: UnknownHostException: {c}", "resolver: SERVFAIL while looking up {c}"]),
    "R2": (["kernel: {c}: Link is Down", "NetworkManager: device {c}: carrier lost", "kernel: {c}: NIC Link is Down", "systemd-networkd: {c}: Lost carrier",
            "bonding: link status definitely down for interface {c}", "ifplugd: link beat lost on {c}"],
           ["kernel: {c}: link becomes not ready, cable unplugged?", "switchd: port {c} went down", "netmon: interface {c} has no carrier"]),
    "R3": (["app: connection to {c} timed out", "curl: Failed to connect to {c}: Connection timed out", "haproxy: server {c} is DOWN, reason: Layer4 timeout",
            "psql: could not connect to {c}: timeout expired", "redis: timeout while connecting to {c}", "nginx: upstream timed out while connecting to {c}"],
           ["java: SocketTimeoutException: connect timed out ({c})", "rsync: failed to connect to {c}: Connection timed out", "probe: no answer from {c} after 30s"]),
    "A1": (["sshd: Failed password for {c} from 203.0.113.9 port 4022", "sshd: Invalid user {c} from 198.51.100.7", "sshd: Connection closed by authenticating user {c} [preauth]",
            "sshd: Failed publickey for {c} from 192.0.2.44", "pam_unix(sshd:auth): authentication failure; user={c}", "sshd: maximum authentication attempts exceeded for {c}"],
           ["sshd: Disconnecting: Too many authentication failures for {c}", "sshd: User {c} not allowed because not listed in AllowUsers", "pam_faillock(sshd:auth): Consecutive login failures for user {c}"]),
    "A2": (["sudo: {c} : user NOT in sudoers ; COMMAND=/bin/cat", "sudo: {c} : command not allowed ; COMMAND=/bin/sh", "sudo: {c} : 3 incorrect password attempts",
            "sudo: user {c} is not allowed to execute '/usr/bin/systemctl' as root", "sudo: {c} : a password is required ; USER=root", "sudo: {c} is not in the sudoers file. This incident will be reported."],
           ["sudo: {c} : authentication failure ; TTY=pts/0 ; USER=root", "sudo: sorry, user {c} may not run sudo on this host", "sudo: denied: {c} tried to run /usr/sbin/reboot as root"]),
    "P1": (["kernel: Out of memory: Killed process 4242 ({c})", "kernel: oom-killer invoked, killed {c}", "systemd: {c}.service: A process of this unit has been killed by the OOM killer.",
            "kubelet: container {c} terminated: OOMKilled", "kernel: Memory cgroup out of memory: Killed process 77 ({c})", "earlyoom: sending SIGKILL to {c}: low memory"],
           ["systemd-oomd: Killed {c} due to memory pressure", "docker: container {c} exited 137, out of memory", "kernel: oom_reaper: reaped process 981 ({c})"]),
    "P2": (["systemd: {c}.service: Main process exited, code=dumped, status=11/SEGV", "systemd: {c}.service: Failed with result 'exit-code'.", "systemd: Failed to start {c}.service",
            "supervisord: exited: {c} (exit status 1; not expected)", "systemd: {c}.service: Start request repeated too quickly.", "kernel: {c}[331]: segfault at 0 ip 00007f"],
           ["monit: process {c} is not running, restart failed", "systemd-coredump: Process 812 ({c}) of user 0 dumped core.", "watchdog: service {c} crashed 3 times in 5 minutes"]),
    "C1": (["certbot: certificate for {c} expires in 3 days", "nginx: SSL certificate for {c} has expired", "curl: SSL certificate problem: certificate has expired ({c})",
            "monitor: TLS cert {c} not renewed, 5 days left", "openssl: verify error: certificate has expired, CN={c}", "certbot: Failed to renew certificate {c}"],
           ["traefik: Unable to obtain ACME certificate for {c}, current one expired", "haproxy: ssl: certificate '{c}' is past its notAfter date", "x509-check: {c} valid for only 2 more days"]),
    "B1": (["restic: backup of {c} failed: repository is locked", "borg: Archive creation for {c} aborted", "backup: job {c} finished with errors",
            "rsnapshot: ERROR: {c} did not finish, snapshot removed", "bacula: Backup {c} *** Backup Error ***", "pg_dump: backup of {c} aborted because of query failure"],
           ["veeam: job {c} ended with status Failed", "duplicity: {c}: backup incomplete, manifest missing", "nightly-dump: {c} was not saved, exit code 2"]),
    "N0": (["systemd: Started {c}.service.", "CRON: (root) CMD (/usr/local/bin/{c})", "systemd: Finished {c}.service.", "sshd: Accepted publickey for deploy from 10.0.0.5 ({c})",
            "logrotate: rotating logs of {c}", "systemd: {c}.service: Deactivated successfully."],
           ["systemd: Reloaded {c}.service.", "anacron: Job `{c}' terminated normally", "dockerd: container {c} started"])}

# D'autres tournures : les deux premières rejoignent la validation, les six suivantes le jeu « varié ».
EN_PLUS = {
    "S1": ["tar: {c}/archive.tar: Cannot write: No space left on device", "zabbix: free disk space is less than 1% on volume {c}", "mysqld: Disk is full writing '{c}/ibtmp1'", "kernel: XFS: {c}: delayed allocation failed, ENOSPC", "influxd: write failed, {c} has no space left", "backup-agent: skipped, {c} is 99% used", "elastic: flood stage disk watermark exceeded on {c}", "lvm: thin pool behind {c} is out of data space"],
    "S2": ["kernel: end_request: critical target error, dev {c}", "udisksd: SMART reports {c} is about to fail", "zed: vdev {c} is degraded, too many checksum errors", "kernel: {c}: rejecting I/O to offline device", "smartd: Device: {c}, Reallocated_Sector_Ct is failing now", "hpssacli: physical drive {c} predictive failure", "kernel: print_req_error: I/O error, dev {c}", "badblocks: 14 bad blocks found on {c}"],
    "R1": ["ssh: Could not resolve hostname {c}: Name or service not known", "docker: lookup {c}: no such host", "wget: unable to resolve host address '{c}'", "python: socket.gaierror: Name or service not known: {c}", "dig: {c}: NXDOMAIN", "git: Could not resolve host: {c}", "exim: DNS lookup of {c} deferred", "consul: no address found for {c}"],
    "R2": ["kernel: {c}: transmit queue stopped, link lost", "ethtool: {c}: Link detected: no", "keepalived: Interface {c} is now down", "dhcpcd: {c}: carrier lost", "lacpd: {c} removed from bundle, no link", "kernel: {c}: Cable disconnected", "ospfd: interface {c} state change to Down", "bridge: port {c} entered disabled state after link loss"],
    "R3": ["ssh: connect to host {c} port 22: Connection timed out", "mysql: Can't connect to server on '{c}' (110)", "kafka: request to node {c} timed out", "etcd: health check for peer {c} could not connect: i/o timeout", "ldap: bind to {c} timed out", "node: Error: ETIMEDOUT {c}", "vpn: peer {c} not responding", "telegraf: timeout exceeded while querying {c}"],
    "A1": ["dropbear: Bad password attempt for {c} from 203.0.113.61", "sshd: error: PAM: Authentication failure for {c}", "sshd: Failed none for invalid user {c} from 198.51.100.20", "sshd: Connection reset by invalid user {c}", "auditd: ssh login by {c} failed", "sshd: Received disconnect during auth, user {c}", "sssd: sshd login denied for {c}, wrong password", "sshd: Failed keyboard-interactive for {c}"],
    "A2": ["sudo: {c} : no valid sudoers sources found, quitting", "auditd: {c} attempted sudo without permission", "sudo: {c} : 1 incorrect password attempt ; COMMAND=/bin/bash", "sudo: {c} : command not allowed ; USER=postgres", "doas: command not permitted for {c}", "sudo: permission refused, {c} is not an administrator", "polkit: {c} is not authorized to run pkexec as root", "sudo: policy plugin rejected request of {c}"],
    "P1": ["kernel: Tasks state: {c} invoked oom-killer: gfp_mask=0x14200ca", "jvm: {c}: java.lang.OutOfMemoryError: Java heap space", "kernel: Out of memory: Kill process 90 ({c}) score 911", "podman: {c} was killed: memory limit reached", "nomad: task {c} OOM killed", "systemd: {c}.service: Failed with result 'oom-kill'.", "cgroup: {c} exceeded its memory limit and was killed", "monitor: {c} terminated by the kernel to free memory"],
    "P2": ["systemd: {c}.service: Unit entered failed state.", "abrt: detected unexpected termination of {c}", "systemd: {c}.service: Control process exited, code=exited status=1", "pm2: app {c} exited with code 1, too many restarts", "kernel: traps: {c}[88] general protection fault", "runit: {c}: runsv: fatal: unable to start", "systemd: {c}.service: Job failed. See journalctl -xe", "health: {c} stopped answering and could not be restarted"],
    "C1": ["postfix: TLS certificate of {c} expired yesterday", "acme.sh: renewal of {c} failed, 4 days remain", "browser-check: {c}: NET::ERR_CERT_DATE_INVALID", "java: CertificateExpiredException: {c}", "caddy: certificate for {c} will expire soon and was not renewed", "ssl-monitor: {c} certificate validity ends tomorrow", "envoy: peer certificate {c} has expired", "vault: pki: leaf certificate {c} is no longer valid"],
    "B1": ["rsync-backup: {c}: some files could not be saved, code 23", "tar-backup: archive of {c} is incomplete", "barman: ERROR: backup {c} failed copying base", "snapper: snapshot {c} could not be created", "bareos: Job {c} canceled, no volume available", "kopia: snapshot of {c} failed", "mysqldump: dump of {c} stopped, lost connection", "timeshift: could not save {c}, target missing"],
    "N0": ["systemd: Starting {c}.service...", "cron: job {c} completed in 2 seconds", "systemd: Stopped {c}.service.", "podman: container {c} is healthy", "systemd: {c}.timer: Triggered normally", "ansible: role {c} ok, nothing changed", "supervisord: success: {c} entered RUNNING state", "systemd: {c}.service: Consumed 1.2s CPU time."]}
for code, tournures in EN_PLUS.items():
    LIGNES[code][0].extend(tournures)                              # 0 à 4 : entraînement. 5 à 7 : validation. 8 à 13 : varié.

CIBLES = {
    "S1": (["/var", "/var/log", "/home", "/srv", "/tmp", "/opt", "/data"], ["/backup", "/mnt/nfs", "/var/lib/docker", "/export"]),
    "S2": (["sda", "sdb", "nvme0n1", "sdc", "sdd", "nvme1n1"], ["sde", "nvme2n1", "sdf"]),
    "R1": (["db.example.com", "api.example.com", "mail.example.org", "repo.example.net", "auth.example.com"], ["ntp.example.org", "ldap.example.net", "files.example.com"]),
    "R2": (["eth0", "eth1", "ens18", "eno1", "bond0"], ["ens3", "eth4", "enp2s0"]),
    "R3": (["10.0.4.12", "10.0.4.31", "192.168.7.20", "10.2.0.9", "172.16.3.5"], ["10.9.8.7", "192.168.40.2", "172.20.1.17"]),
    "A1": (["root", "admin", "alice", "bob", "deploy", "oracle"], ["carol", "guest", "jenkins"]),
    "A2": (["alice", "bob", "deploy", "ines", "www-data"], ["carol", "malik", "jenkins"]),
    "P1": (["postgres", "java", "redis", "node", "mysqld", "python3"], ["elasticsearch", "clamd", "grafana"]),
    "P2": (["nginx", "postgresql", "redis", "sshd", "grafana", "cups"], ["haproxy", "mariadb", "dovecot"]),
    "C1": (["www.example.com", "api.example.com", "shop.example.org", "git.example.net"], ["login.example.com", "vpn.example.org", "wiki.example.net"]),
    "B1": (["home", "postgres", "etc", "mail", "photos"], ["wiki", "ldap", "invoices"]),
    "N0": (["nginx", "logrotate", "backup", "apt-daily", "session-4"], ["fstrim", "chrony", "man-db"])}
MACHINES = (["prod-web1", "prod-db1", "prod-app3", "test-web1", "test-db2", "dev-ci1", "dev-app1", "prod-mail1", "test-app4"], ["prod-cache7", "test-proxy2", "prod-ldap4", "dev-build9"])

# Des lignes qu'aucun code ne couvre : d'abord pour apprendre à le dire, ensuite pour vérifier.
AILLEURS = (["temperature: CPU core 3 at 96C, throttling", "usb 1-1: new high-speed USB device number 7", "cups: printer hp-2 is out of paper", "kernel: CPU frequency scaled down",
             "license: feature cad_pro expired", "postfix: message size exceeds limit", "bluetoothd: pairing request from unknown device", "firewalld: rule 12 dropped 4031 packets",
             "selinux: policy version mismatch", "ansible: 3 hosts changed", "kernel: microcode updated early", "door-sensor: rack 4 opened", "locale: cannot set LC_ALL", "apache: client denied by server configuration",
             "named: zone transfer refused for peer", "kernel: perf: interrupt took too long", "thermald: fan profile changed to quiet", "scanner: 14 open ports found", "git: merge conflict in main.tf", "webcam: device opened by zoom",
             "kvm: nested virtualization disabled", "mailman: list ops has 40 pending messages", "snmpd: unknown community string", "jenkins: build 412 is unstable", "lpd: job 18 stalled", "audio: sample rate not supported",
             "x11: display :1 already locked", "dhcpd: pool 10.0.9.0 has 2 free leases", "ansible: playbook skipped 12 tasks", "kernel: entropy pool initialized", "varnish: hit rate dropped to 31%", "terraform: state drift detected",
             "squid: cache digest rebuilt", "gpg: key 0xAB12 will expire", "yum: 41 packages can be upgraded", "samba: protocol negotiation failed", "nfsd: too many open connections", "barcode: scanner unplugged",
             "crypto: self-test took 9 ms", "kernel: audit backlog limit exceeded"],
            ["chronyd: System clock wrong by 412 seconds", "ups: on battery, 11 minutes remaining", "fail2ban: Ban 203.0.113.80", "ipmi: fan 2 speed below threshold", "clamav: Eicar-Test-Signature FOUND in upload",
             "gpu: fallen off the bus", "rabbitmq: queue mails has 90000 messages", "kernel: watchdog: soft lockup on CPU 2", "badge-reader: card 7781 rejected", "php: deprecated function call in cart.php",
             "ldap: schema violation in entry", "elastic: cluster health is yellow", "tftp: firmware image downloaded", "vault: seal status changed", "npm: 3 high severity vulnerabilities", "kernel: hugepages reserved: 128",
             "puppet: catalog compiled in 2.1 seconds", "acpi: lid closed", "radius: unknown NAS address", "wifi: channel 6 is congested"])


def urgence(code, machine):
    """La règle de la maison : la production d'abord, et rien pour les messages ordinaires."""
    return "none" if code == "N0" else "high" if machine.startswith("prod-") else "low"


def exemple(code, tournure, cible, machine):
    return {"ligne": f"{machine} {tournure.replace('{c}', cible)}", "fiche": {"code": code, "target": cible, "urgency": urgence(code, machine)}}


def entre(debut, fin):
    return lambda liste: liste[debut:fin]


def tirer(alea, cote, par_code, vues, tournures=list):
    sortie = []
    for code in CODES:
        gardes = 0
        while gardes < par_code:
            e = exemple(code, alea.choice(tournures(LIGNES[code][cote])), alea.choice(CIBLES[code][cote]), alea.choice(MACHINES[cote]))
            if e["ligne"] not in vues:
                vues.add(e["ligne"])
                sortie.append(e)
                gardes += 1
    alea.shuffle(sortie)
    return sortie


def brut(alea):
    """Ce que l'on reçoit vraiment : de bons exemples, et tout le reste."""
    bons = tirer(alea, 0, 40, set())
    faux = [dict(alea.choice(bons), fiche=dict(alea.choice(bons)["fiche"], **{"target": "charlene"})) for _ in range(9)]
    for e in faux:
        e["fiche"] = {"code": e["fiche"]["code"], "target": "charlene", "urgency": urgence(e["fiche"]["code"], e["ligne"])}
    autres = {"S1": "S2", "P1": "P2", "R1": "R3"}
    contraires = [{"ligne": e["ligne"].replace("prod-", "test-"), "fiche": {"code": autres[e["fiche"]["code"]], "target": e["fiche"]["target"], "urgency": "low"}}
                  for e in bons if e["fiche"]["code"] in autres and e["ligne"].startswith("prod-")][:12]
    fuites = tirer(alea, 1, 1, set())
    martele = [exemple("N0", "systemd: Started {c}.service.", f"job-{i}", "prod-web1") for i in range(60)]
    secrets = [{"ligne": "prod-app3 app: retry login password=hunter2 on 10.0.4.12", "fiche": {"code": "R3", "target": "10.0.4.12", "urgency": "high"}}]
    vieux = [{"ligne": e["ligne"], "fiche": dict(e["fiche"], code="DISK")} for e in bons if e["fiche"]["code"] == "S1"][:7]
    distraits = [{"ligne": e["ligne"], "fiche": dict(e["fiche"], urgency="low")} for e in bons if e["fiche"]["urgency"] == "high"][:11]
    tout = bons + faux + contraires + fuites + martele + secrets + vieux + distraits + bons[:15] + [{"ligne": "prod-web1 nginx: restarted", "code": "N0"}]
    alea.shuffle(tout)
    return tout


def ecrire(nom, exemples):
    (ICI / nom).write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in exemples), encoding="utf-8")
    print(f"{nom:20} {len(exemples):4} lignes")


if __name__ == "__main__":
    alea, vues = random.Random(27), set()
    ecrire("entrainement.jsonl", tirer(alea, 0, 50, vues, entre(0, 5)))
    ecrire("facile.jsonl", tirer(alea, 0, 8, vues, entre(0, 5)))
    ecrire("validation.jsonl", tirer(alea, 0, 12, vues, entre(5, 8)))
    ecrire("test.jsonl", tirer(alea, 1, 15, vues))
    ecrire("varie.jsonl", tirer(alea, 0, 50, set(), lambda l: l[:5] + l[8:]))
    ecrire("repetitif.jsonl", tirer(alea, 0, 50, set(), entre(0, 2)))
    ecrire("ailleurs.jsonl", [{"ligne": f"{alea.choice(MACHINES[0])} {l}"} for l in AILLEURS[0]])
    ecrire("ailleurs-test.jsonl", [{"ligne": f"{alea.choice(MACHINES[1])} {l}"} for l in AILLEURS[1]])
    ecrire("brut.jsonl", brut(alea))
    ecrire("grand.jsonl", tirer(alea, 0, 200, set(), lambda l: l[:5] + l[8:]))
