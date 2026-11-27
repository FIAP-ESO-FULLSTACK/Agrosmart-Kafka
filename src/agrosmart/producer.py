import time

from agrosmart.kafka_service import KafkaService
from agrosmart.models import WeatherReading
from agrosmart.weather_service import FarmWeatherService, WeatherApiError


class Producer:
    """Coordena a coleta periodica, a deduplicacao e o envio das leituras."""

    def __init__(
        self,
        weather_service: FarmWeatherService,
        kafka_service: KafkaService,
        interval_seconds: int = 300,
        publish_repeated: bool = False,
    ) -> None:
        """Inicializa o orquestrador com os servicos e politica de publicacao.

        Args:
            weather_service: Servico que coleta as leituras meteorologicas.
            kafka_service: Servico que publica leituras no Kafka.
            interval_seconds: Intervalo entre rodadas, em segundos.
            publish_repeated: Se verdadeiro, publica timestamps ja vistos.
        """
        self.weather_service = weather_service
        self.kafka_service = kafka_service
        self.interval_seconds = interval_seconds
        self.publish_repeated = publish_repeated
        self.last_timestamps: dict[str, str | None] = {}

    def run_once(self) -> int:
        """Executa uma rodada de coleta e publicacao.

        Returns:
            Quantidade de leituras submetidas ao Kafka.
        """
        readings = self.weather_service.get_current_readings()
        new_readings = [
            reading
            for reading in readings
            if self._should_publish(reading)
        ]
        published = self.kafka_service.publish(new_readings)
        print(f"Rodada: {published} de {len(readings)} leituras publicadas")
        return published

    def run(self) -> None:
        """Repete as rodadas ate receber Ctrl+C e descarrega mensagens pendentes."""
        print(
            "Producer iniciado. "
            f"Topico: {self.kafka_service.topic}, "
            f"intervalo: {self.interval_seconds}s"
        )
        try:
            while True:
                try:
                    self.run_once()
                except WeatherApiError as error:
                    print(f"Erro ao buscar dados meteorologicos: {error}")
                time.sleep(self.interval_seconds)
        except KeyboardInterrupt:
            print("Encerrando...")
        finally:
            self.kafka_service.flush()

    def _should_publish(self, reading: WeatherReading) -> bool:
        """Decide se a leitura deve ser publicada e atualiza o timestamp visto.

        Args:
            reading: Leitura a avaliar.

        Returns:
            True se a leitura deve ser publicada; caso contrario, False.
        """
        farm_id = reading.farm.id
        timestamp = reading.weather.timestamp
        already_published = self.last_timestamps.get(farm_id) == timestamp
        if already_published and not self.publish_repeated:
            return False

        self.last_timestamps[farm_id] = timestamp
        return True
