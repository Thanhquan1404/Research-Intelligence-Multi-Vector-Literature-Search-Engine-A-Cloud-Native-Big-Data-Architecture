#!/usr/bin/env bash
set -euo pipefail

BOOTSTRAP_SERVER="${KAFKA_BOOTSTRAP_SERVER:-kafka:9094}"
KAFKA_BIN="/opt/kafka/bin/kafka-topics.sh"
if [ ! -f "$KAFKA_BIN" ]; then
  KAFKA_BIN="kafka-topics.sh"
fi

echo "Waiting for Kafka broker at ${BOOTSTRAP_SERVER}..."
until $KAFKA_BIN --bootstrap-server "${BOOTSTRAP_SERVER}" --list > /dev/null 2>&1; do
  sleep 1
done

echo "Idempotently provisioning Kafka topics on ${BOOTSTRAP_SERVER}..."
# 1. arvix-urls (2 partitions)
$KAFKA_BIN --bootstrap-server "${BOOTSTRAP_SERVER}" --create --if-not-exists \
  --topic arvix-urls --partitions 2 --replication-factor 1

# 2. pdf-ready (4 partitions for parallel extraction workers)
$KAFKA_BIN --bootstrap-server "${BOOTSTRAP_SERVER}" --create --if-not-exists \
  --topic pdf-ready --partitions 4 --replication-factor 1

# 3. json-extracted (2 partitions, LZ4 compressed for text payloads)
$KAFKA_BIN --bootstrap-server "${BOOTSTRAP_SERVER}" --create --if-not-exists \
  --topic json-extracted --partitions 2 --replication-factor 1 \
  --config compression.type=lz4

# 4. arxiv-dlq (2 partitions for dead letter queue)
$KAFKA_BIN --bootstrap-server "${BOOTSTRAP_SERVER}" --create --if-not-exists \
  --topic arxiv-dlq --partitions 2 --replication-factor 1

echo "Configured Kafka topics successfully:"
$KAFKA_BIN --bootstrap-server "${BOOTSTRAP_SERVER}" --list
