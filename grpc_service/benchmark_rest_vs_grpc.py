"""
Baladiya-Trust - Benchmark REST (JSON/HTTP 1.1) vs gRPC (Protobuf/HTTP 2) (Étudiant 2)

Envoie les MÊMES relevés simulés :
  - REST              : 1 requête POST JSON par relevé (comme un endpoint DRF classique)
  - gRPC unary        : 1 appel binaire par relevé
  - gRPC streaming    : 1 seul flux client-streaming binaire
et compare : temps total, débit (paquets/s) et taille moyenne d'un message.

Pour mesurer UNIQUEMENT la couche transport, les 3 serveurs font le même travail minimal
(désérialiser + vérifier la signature HMAC). Le ML est exclu car il coûte autant
quel que soit le protocole et masquerait la différence.

Lancer :  python grpc_service/benchmark_rest_vs_grpc.py
"""
from __future__ import annotations

import http.client
import json
import os
import sys
import threading
import time
from concurrent import futures
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import grpc

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
for p in (HERE, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import baladiya_pb2               # noqa: E402
import baladiya_pb2_grpc          # noqa: E402
from baladiya_server import packet_to_dict  # noqa: E402
from simulator.baladiya_simulator import iter_packets, simulate, verify_signature  # noqa: E402

REST_PORT, GRPC_PORT = 8765, 50052
REPETITIONS = 5  # on envoie 5 fois le jeu de données pour une mesure plus stable


# ---------------- Serveur REST minimal ----------------
class RestHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"   # connexion keep-alive (comparaison équitable)

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        ok = verify_signature(json.loads(body))
        out = json.dumps({"accepted": ok}).encode()
        self.send_response(201)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *args):  # silence
        pass


# ---------------- Serveur gRPC minimal ----------------
class BenchServicer(baladiya_pb2_grpc.ChantierTelemetryServiceServicer):
    def StreamTelemetry(self, request_iterator, context):
        n = sum(verify_signature(packet_to_dict(pkt)) for pkt in request_iterator)
        return baladiya_pb2.IngestAck(accepted_count=n)

    def EvaluateChantier(self, request, context):
        return baladiya_pb2.EvaluationResponse(chantier_code=request.chantier_code, status="NORMAL")


def bench_rest(packets: list[dict]) -> float:
    srv = ThreadingHTTPServer(("127.0.0.1", REST_PORT), RestHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    conn = http.client.HTTPConnection("127.0.0.1", REST_PORT)
    t0 = time.perf_counter()
    for p in packets:
        conn.request("POST", "/api/v1/telemetry/", body=json.dumps(p),
                     headers={"Content-Type": "application/json"})
        conn.getresponse().read()
    dt = time.perf_counter() - t0
    conn.close()
    srv.shutdown()
    return dt


def bench_grpc(packets: list[dict]) -> tuple[float, float]:
    srv = grpc.server(futures.ThreadPoolExecutor(max_workers=8))
    baladiya_pb2_grpc.add_ChantierTelemetryServiceServicer_to_server(BenchServicer(), srv)
    srv.add_insecure_port(f"127.0.0.1:{GRPC_PORT}")
    srv.start()
    msgs = [baladiya_pb2.ChantierPacket(**p) for p in packets]
    with grpc.insecure_channel(f"127.0.0.1:{GRPC_PORT}") as ch:
        stub = baladiya_pb2_grpc.ChantierTelemetryServiceStub(ch)
        stub.EvaluateChantier(baladiya_pb2.ChantierRequest(chantier_code="warmup"))  # connexion
        # gRPC unary : 1 appel par paquet (réutilise un stream de 1 message)
        t0 = time.perf_counter()
        for m in msgs:
            stub.StreamTelemetry(iter([m]))
        t_unary = time.perf_counter() - t0
        # gRPC client-streaming : tout le flux en un seul appel
        t0 = time.perf_counter()
        stub.StreamTelemetry(iter(msgs))
        t_stream = time.perf_counter() - t0
    srv.stop(0)
    return t_unary, t_stream


if __name__ == "__main__":
    packets = list(iter_packets(simulate(seed=7))) * REPETITIONS
    n = len(packets)
    json_size = sum(len(json.dumps(p).encode()) for p in packets) / n
    pb_size = sum(len(baladiya_pb2.ChantierPacket(**p).SerializeToString()) for p in packets) / n

    print(f"Envoi de {n} relevés avec chaque protocole...")
    t_rest = bench_rest(packets)
    t_unary, t_stream = bench_grpc(packets)

    print(f"\n=== Benchmark transport sur {n} relevés de chantiers ===")
    print(f"{'Protocole':<32}{'Temps (s)':>10}{'Paquets/s':>12}{'Taille msg (octets)':>22}")
    for name, t, size in (("REST (JSON, 1 POST/paquet)", t_rest, json_size),
                          ("gRPC unary (1 appel/paquet)", t_unary, pb_size),
                          ("gRPC client-streaming", t_stream, pb_size)):
        print(f"{name:<32}{t:>10.2f}{n / t:>12.0f}{size:>22.0f}")
    print(f"\ngRPC streaming est {t_rest / t_stream:.1f}x plus rapide que REST "
          f"et ses messages sont {100 * (1 - pb_size / json_size):.0f} % plus légers.")

# Baladiya-Trust - Technical responsibilities: Houmli Rawen
