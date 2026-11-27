from dataclasses import dataclass


@dataclass(frozen=True)
class Farm:
    """Dados de identificacao e localizacao de uma fazenda.

    Args:
        id: Identificador unico da fazenda.
        name: Nome da fazenda.
        state: Sigla do estado onde fica a fazenda.
        crop: Cultura agricola monitorada.
        latitude: Latitude da fazenda.
        longitude: Longitude da fazenda.
    """

    id: str
    name: str
    state: str
    crop: str
    latitude: float
    longitude: float


@dataclass(frozen=True)
class CurrentWeather:
    """Condicoes meteorologicas atuais retornadas para uma localidade.

    Args:
        timezone: Fuso horario retornado pela API.
        timestamp: Horario da leitura.
        temperature: Temperatura atual em graus Celsius.
        relative_humidity: Umidade relativa em porcentagem.
        precipitation: Precipitacao atual em milimetros.
        weather_description: Descricao legivel do codigo meteorologico.
        weather_code: Codigo meteorologico da Open-Meteo.
    """

    timezone: str | None
    timestamp: str | None
    temperature: float | None
    relative_humidity: int | None
    precipitation: float | None
    weather_description: str
    weather_code: int | None


@dataclass(frozen=True)
class WeatherReading:
    """Leitura meteorologica associada a fazenda correspondente.

    Args:
        farm: Fazenda a que a leitura pertence.
        weather: Condicoes meteorologicas atuais da fazenda.
    """

    farm: Farm
    weather: CurrentWeather

    def to_message(self) -> dict[str, str | int | float | None]:
        """Converte a leitura para o formato plano publicado no Kafka.

        Returns:
            Dicionario com os campos publicados no evento Kafka.
        """
        return {
            "farm_id": self.farm.id,
            "farm_name": self.farm.name,
            "timezone": self.weather.timezone,
            "timestamp": self.weather.timestamp,
            "temperature": self.weather.temperature,
            "relative_humidity": self.weather.relative_humidity,
            "precipitation": self.weather.precipitation,
            "weather_description": self.weather.weather_description,
            "weather_code": self.weather.weather_code,
        }
