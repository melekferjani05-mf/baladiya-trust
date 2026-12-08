# n8n - Baladiya-Trust Docker Setup

## 1. Start n8n

docker compose --env-file .env.docker up -d n8n

Open http://localhost:15678 and create a local account.

## 2. Import the workflow

Import the following file:

workflows/tunisovereign_n8n_boundary_workflow.json

The workflow contains seven nodes and two notification branches:
- CRITICAL_ANOMALY: critical construction anomalies.
- BLOCKCHAIN_ANCHORED: verified local blockchain receipts.

## 3. Configure webhook authentication

Open the Webhook node.

- Method: POST
- Path: baladiya-alert
- Authentication: Header Auth
- Header Name: X-Baladiya-Secret
- Header Value: BALADIYA_N8N_SECRET from .env.docker

Never publish or share the secret.

## 4. Configure SMTP

Configure your own SMTP credentials in both email nodes.

Replace the placeholder sender and recipient addresses.

For Gmail, use an application password when required.

## 5. Publish the workflow

Publish the workflow in n8n.

Internal production webhook:
http://n8n:5678/webhook/baladiya-alert

External production webhook:
http://localhost:15678/webhook/baladiya-alert

## 6. Start the notification worker

Only after configuring and publishing the workflow:

docker compose --env-file .env.docker --profile notifications up -d notification-worker

## 7. Monitor notifications

docker compose --env-file .env.docker logs -f notification-worker

The worker monitors Django telemetry and blockchain receipts.

Its telemetry cursor and notified transaction hashes
are stored in a persistent Docker volume.

On first startup, historical telemetry is skipped.
Existing eligible blockchain receipts may be notified.

## Security and limitations

- No SMTP credentials are stored in the exported workflow.
- The webhook requires Header Auth.
- Docker host ports are bound to localhost.
- HTTP 200 confirms webhook acceptance, not email delivery.
- Persistent notification tracking reduces duplicates.
- Exactly-once email delivery is not guaranteed.
- Blockchain transactions use a local Anvil test network.
- No real financial transfer is performed.
- Docker runtime validation completed successfully.
- Both notification branches executed successfully in n8n.
- SMTP authentication errors were followed by successful executions.
- Final inbox delivery remains to be confirmed.

<!-- Baladiya-Trust - Technical responsibilities: Mohamed Khalil Jbali -->
