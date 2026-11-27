import os

from agrosmart.farms import MONITORED_FARMS
from agrosmart.kafka_service import KafkaService
from agrosmart.producer import Producer
from agrosmart.weather_service import FarmWeatherService


def main() -> None:
    """Monta as dependencias a partir do ambiente e inicia o producer."""
    kafka_service = KafkaService(
        bootstrap_servers=os.getenv("KAFKA_BOOTSTRAP", "localhost:9092"),
        topic=os.getenv("KAFKA_TOPIC", "weather-readings"),
    )
    weather_service = FarmWeatherService(farms=MONITORED_FARMS)
    producer = Producer(
        weather_service=weather_service,
        kafka_service=kafka_service,
        interval_seconds=int(os.getenv("INTERVALO_SEGUNDOS", "300")),
        publish_repeated=os.getenv("PUBLICAR_REPETIDOS", "false").lower()
        == "true",
    )
    producer.run()
