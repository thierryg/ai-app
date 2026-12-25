{{- define "etiquettes" -}}
app.kubernetes.io/part-of: plateforme
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ .Chart.Name }}-{{ .Chart.Version }}
{{- end }}

{{- define "adresse-modele" -}}
{{ ternary "http://modele:11434/v1" .Values.modele.url .Values.modele.interne }}
{{- end }}

{{- define "prudence" -}}
allowPrivilegeEscalation: false
readOnlyRootFilesystem: true
capabilities: {drop: [ALL]}
{{- end }}

{{- /* Le même pod pour la version servie et pour la version à l'essai : seule l'image change. */ -}}
{{- define "api" -}}
{{- $r := .racine -}}
automountServiceAccountToken: false                             # L'API ne parle pas au cluster. Elle n'a donc pas de clé.
securityContext: {runAsNonRoot: true, runAsUser: 65534, seccompProfile: {type: RuntimeDefault}}
terminationGracePeriodSeconds: 45
containers:
- name: api
  image: "{{ $r.Values.api.image }}:{{ .version }}"
  imagePullPolicy: IfNotPresent
  ports: [{name: http, containerPort: 8000}]
  env:
  - {name: VERSION, value: {{ .version | quote }}}
  - {name: LLM_BASE_URL, value: {{ ternary "http://gateway:8100/v1" (include "adresse-modele" $r) $r.Values.gateway.actif | quote }}}
  - {name: LLM_MODEL, value: {{ ternary "assistant" $r.Values.modele.nom $r.Values.gateway.actif | quote }}}
  {{- if $r.Values.gateway.actif }}
  - name: LLM_API_KEY
    valueFrom: {secretKeyRef: {name: gateway, key: cle}}
  {{- end }}
  - {name: CONSERVATION_JOURS, value: {{ $r.Values.api.conservationJours | quote }}}
  - name: DATABASE_URL
    valueFrom: {secretKeyRef: {name: {{ $r.Values.base.secret }}, key: adresse}}
  startupProbe:  {httpGet: {path: /sante, port: http}, periodSeconds: 1, failureThreshold: 30}
  livenessProbe: {httpGet: {path: /sante, port: http}, periodSeconds: 10, failureThreshold: 3}
  readinessProbe: {httpGet: {path: /pret, port: http}, periodSeconds: 3, timeoutSeconds: 2, failureThreshold: 2}
  lifecycle: {preStop: {sleep: {seconds: 3}}}                   # Le temps que l'on cesse de lui envoyer des demandes.
  resources: {{- toYaml $r.Values.api.ressources | nindent 4 }}
  securityContext: {{- include "prudence" $r | nindent 4 }}
{{- end }}
