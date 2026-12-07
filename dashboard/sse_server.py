import time
import random

def generate_sse_events():
    """Simule un flux SSE (Server-Sent Events) pour les alertes en temps réel."""
    events = [
        "Nouvelle proposition citoyenne reçue à Kasserine",
        "Alerte : Budget municipal bientôt épuisé",
        "Transaction ZK validée sur la blockchain",
        "Anomalie détectée par l'IA sur la route P001"
    ]
    while True:
        yield f"data: {random.choice(events)}\n\n"
        time.sleep(5)

if __name__ == "__main__":
    print("Serveur SSE simulé lancé. En attente d'événements...")
    for event in generate_sse_events():
        print(event)