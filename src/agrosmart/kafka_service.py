import json

import confluent_kafka

from agrosmart.models import WeatherReading


class KafkaService:
    """Serializa e publica leituras no topico Kafka configurado."""

    def __init__(self, bootstrap_servers: str, topic: str) -> None:
        """Inicializa a conexao Kafka para o broker e topico informados.

        Args:
            bootstrap_servers: Endereco do broker Kafka.
            topic: Topico em que as leituras serao publicadas.
        """
        self.topic = topic
        self.kafka = confluent_kafka.Producer(
            {"bootstrap.servers": bootstrap_servers}
        )

    def publish(self, readings: list[WeatherReading]) -> int:
        """Enfileira as leituras, aguarda a entrega e informa quantas submeteu.

        Args:
            readings: Leituras a serializar e enviar ao Kafka.

        Returns:
            Quantidade de leituras submetidas ao produtor Kafka.
        """
        for reading in readings:
            self.kafka.produce(
                self.topic,
                key=reading.farm.id,
                value=json.dumps(reading.to_message(), ensure_ascii=False),
                callback=self._on_delivery,
            )
        self.kafka.flush()
        return len(readings)

    def flush(self) -> None:
        """Aguarda a conclusao das mensagens pendentes no produtor Kafka."""
        self.kafka.flush()

    @staticmethod
    def _on_delivery(error, message) -> None:
        """Registra o resultado da entrega de uma mensagem Kafka.

        Args:
            error: Erro de entrega ou None quando a mensagem foi entregue.
            message: Mensagem cujo resultado de entrega foi recebido.
        """
        if error is not None:
            print(f"Falha ao publicar: {error}")
            return

        print(
            f"Publicado: chave={message.key().decode()} "
            f"particao={message.partition()} offset={message.offset()}"
        )
