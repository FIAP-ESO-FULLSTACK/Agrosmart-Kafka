from collections.abc import Sequence
from typing import Any, ClassVar

import requests

from agrosmart.models import CurrentWeather, Farm, WeatherReading


class WeatherApiError(Exception):
    """Falha na consulta a Open-Meteo ou resposta fora do formato esperado."""


class FarmWeatherService:
    """Busca na Open-Meteo o clima atual das fazendas monitoradas."""

    API_URL = "https://api.open-meteo.com/v1/forecast"
    WEATHER_CODES: ClassVar[dict[int, str]] = {
        0: "Ceu limpo",
        1: "Predominantemente limpo",
        2: "Parcialmente nublado",
        3: "Nublado",
        45: "Nevoa",
        48: "Nevoa com formacao de geada",
        51: "Chuvisco leve",
        53: "Chuvisco moderado",
        55: "Chuvisco intenso",
        56: "Chuvisco congelante leve",
        57: "Chuvisco congelante intenso",
        61: "Chuva leve",
        63: "Chuva moderada",
        65: "Chuva forte",
        66: "Chuva congelante leve",
        67: "Chuva congelante forte",
        71: "Neve leve",
        73: "Neve moderada",
        75: "Neve forte",
        77: "Graos de neve",
        80: "Pancadas de chuva leves",
        81: "Pancadas de chuva moderadas",
        82: "Pancadas de chuva intensas",
        85: "Pancadas de neve leves",
        86: "Pancadas de neve fortes",
        95: "Tempestade",
        96: "Tempestade com granizo leve",
        97: "Tempestade forte",
        99: "Tempestade com granizo forte",
    }

    def __init__(self, farms: Sequence[Farm]) -> None:
        """Inicializa o serviço com as fazendas monitoradas.

        Args:
            farms: Fazendas cujas coordenadas serao consultadas.
        """
        self.farms = tuple(farms)

    def get_current_readings(self) -> list[WeatherReading]:
        """Consulta o clima e retorna uma leitura associada a cada fazenda.

        Returns:
            Leituras meteorologicas na mesma ordem das fazendas configuradas.

        Raises:
            WeatherApiError: Se a requisicao falhar ou a resposta for invalida.
        """
        params = {
            "latitude": ",".join(str(farm.latitude) for farm in self.farms),
            "longitude": ",".join(str(farm.longitude) for farm in self.farms),
            "current": [
                "temperature_2m",
                "relative_humidity_2m",
                "precipitation",
                "weathercode",
            ],
            "timezone": "auto",
        }

        try:
            response = requests.get(self.API_URL, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
        except requests.exceptions.RequestException as error:
            raise WeatherApiError(str(error)) from error

        if isinstance(data, dict):
            data = [data]
        if (
            not isinstance(data, list)
            or len(data) != len(self.farms)
            or any(not isinstance(item, dict) for item in data)
        ):
            raise WeatherApiError(
                f"Esperadas {len(self.farms)} respostas da Open-Meteo; "
                f"recebidas {len(data) if isinstance(data, list) else 'invalidas'}."
            )

        return [
            WeatherReading(farm=farm, weather=self._parse_current(item))
            for farm, item in zip(self.farms, data, strict=True)
        ]

    def _parse_current(self, item: dict[str, Any]) -> CurrentWeather:
        """Converte a resposta da API para o modelo de clima atual.

        Args:
            item: Resposta JSON da Open-Meteo para uma fazenda.

        Returns:
            Condicoes climaticas extraidas da resposta.
        """
        current = item.get("current", {})
        weather_code = current.get("weathercode")
        return CurrentWeather(
            timezone=item.get("timezone"),
            timestamp=current.get("time"),
            temperature=current.get("temperature_2m"),
            relative_humidity=current.get("relative_humidity_2m"),
            precipitation=current.get("precipitation"),
            weather_description=self.WEATHER_CODES.get(
                weather_code, "Codigo de clima desconhecido"
            ),
            weather_code=weather_code,
        )
