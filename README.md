# AgroSmart Weather Stream

Pipeline de dados em streaming para o AgroSmart: consulta periodicamente o clima
de fazendas fictícias, publica as leituras no Apache Kafka e executa os serviços
em containers com Docker Compose.

> Projeto acadêmico (FIAP). Os dados vêm da API [Open-Meteo](https://open-meteo.com),
> usada no plano gratuito, que é restrito a uso não comercial.

Como o enunciado pede empacotar "uma ou mais partes" da solução, três partes
rodam em containers: o broker Kafka, o producer e o Kafka UI.

## Arquitetura

```mermaid
flowchart LR
    F["Fazendas monitoradas<br/>farms.py"] --> S["FarmWeatherService"]
    API["Open-Meteo API"] -->|"HTTP: clima atual"| S
    S -->|"WeatherReading"| P["Producer"]
    P --> KS["KafkaService"]
    KS -->|"chave = farm_id"| K["Kafka (KRaft)<br/>tópico weather-readings<br/>3 partições"]
    K --> UI["Kafka UI<br/>localhost:8080"]
    K --- V[("volume kafka-data")]
```

| Serviço | Imagem | Função |
|---|---|---|
| `kafka` | `apache/kafka:4.4.0` | Broker e controller no mesmo container (modo KRaft, sem Zookeeper) |
| `producer` | build local (`Dockerfile`) | Consulta as fazendas e publica leituras no Kafka |
| `kafka-ui` | `ghcr.io/kafbat/kafka-ui` | Painel web para ver tópicos, partições e mensagens |

No código, `FarmWeatherService` consulta a Open-Meteo e associa cada resposta
à fazenda correspondente; `Producer` coordena as rodadas e
`KafkaService` envia as mensagens. O ponto de entrada em
`src/agrosmart/__init__.py` monta esses componentes e lê as variáveis de
ambiente.

| Código | Arquivo | Responsabilidade |
|---|---|---|
| `Farm`, `CurrentWeather`, `WeatherReading` | `src/agrosmart/models.py` | Modelos dos dados |
| `MONITORED_FARMS` | `src/agrosmart/farms.py` | Lista das fazendas monitoradas |
| `FarmWeatherService` | `src/agrosmart/weather_service.py` | Consulta a API e associa clima às fazendas |
| `Producer` | `src/agrosmart/producer.py` | Coordena coleta, deduplicação e publicação |
| `KafkaService` | `src/agrosmart/kafka_service.py` | Serializa e publica leituras no Kafka |
| `main()` | `src/agrosmart/__init__.py` | Monta os serviços e inicia o producer |

Os containers conversam pela rede do Compose usando os nomes dos serviços. O
producer conecta ao Kafka em `kafka:19092`; o Kafka UI fica disponível no host
em <http://localhost:8080>.

## Como rodar

Requisito: Docker com Docker Compose.

```bash
docker compose up -d --build
docker compose ps
```

- Painel: <http://localhost:8080> (Topics > `weather-readings` > Messages)
- Acompanhar os logs: `docker compose logs -f producer`
- Parar mantendo os dados: `docker compose down`
- Parar e apagar também os dados do Kafka: `docker compose down -v`

O tópico `weather-readings` é criado automaticamente na primeira publicação,
com 3 partições.

Para iniciar uma demonstração sem mensagens antigas, remova o volume do Kafka
antes de subir os serviços:

```bash
docker compose down -v --remove-orphans
docker compose up --build
```

O segundo comando mantém os logs dos containers visíveis no terminal. Use
`Ctrl+C` para interromper a execução.

## Fluxo de dados

1. A cada rodada, o producer faz **uma única chamada** à Open-Meteo com as
   coordenadas de todas as fazendas.
2. Para cada fazenda, monta uma mensagem JSON com `farm_id`, `farm_name`,
   `timezone`, `timestamp`, `temperature`, `relative_humidity`,
   `precipitation`, `weather_description` e `weather_code`.
3. Publica no tópico `weather-readings` usando o `farm_id` como chave.
4. Por padrão, o producer guarda em memória o último `timestamp` de cada
   fazenda e não publica novamente uma leitura com o mesmo horário. Essa
   deduplicação vale enquanto o processo está em execução; no modo demonstração,
   ela pode ser desativada pela configuração descrita abaixo.

Exemplo de mensagem:

```json
{
  "farm_id": "1",
  "farm_name": "Fazenda",
  "timezone": "America/Cuiaba",
  "timestamp": "2026-11-23T18:15",
  "temperature": 25.9,
  "relative_humidity": 93,
  "precipitation": 0.0,
  "weather_description": "Parcialmente nublado",
  "weather_code": 2
}
```

## Configuração do producer

Lida de variáveis de ambiente, com valores padrão para rodar fora do Docker.

| Variável | Padrão fora do Compose | Valor no Compose | Para que serve |
|---|---|---|---|
| `KAFKA_BOOTSTRAP` | `localhost:9092` | `kafka:19092` | Endereço do Kafka |
| `KAFKA_TOPIC` | `weather-readings` | `weather-readings` | Tópico de destino |
| `INTERVALO_SEGUNDOS` | `300` | `10` | Pausa entre rodadas |
| `PUBLICAR_REPETIDOS` | `false` | `true` | Publica novamente leituras com o mesmo timestamp |

**Modo demonstração.** O Compose está configurado para consultar a API a cada
10 segundos e publicar leituras repetidas, para facilitar a visualização de
mensagens chegando. Como a API pode manter o mesmo timestamp entre consultas,
essas mensagens podem conter os mesmos dados. Para o comportamento padrão,
use `INTERVALO_SEGUNDOS=300` e `PUBLICAR_REPETIDOS=false`.

## Decisões de projeto

- **Chave = `farm_id`.** O Kafka escolhe a partição pelo hash da chave, então as
  leituras de uma mesma fazenda ficam sempre na mesma partição e mantêm a ordem.
  A ordem não é garantida entre partições diferentes.
- **3 partições.** Com 5 fazendas, algumas dividem a mesma partição, o que é
  esperado em um hash com poucas chaves.
- **KRaft.** O próprio Kafka faz o papel que era do Zookeeper, e o container
  `kafka` acumula os papéis de broker e controller.
- **Três listeners.** `HOST` (`localhost:9092`) para quem roda no Mac,
  `CONTAINERS` (`kafka:19092`) para os outros containers e `CONTROLLER`
  (interno). Cada cliente precisa receber um endereço que consiga alcançar.
- **Persistência.** O log do Kafka fica no volume `kafka-data`, que sobrevive a
  `docker compose down`.
- **Versões fixas.** Imagens e dependências Python (`uv.lock`) fixas, para o
  ambiente ser reproduzível.
- **Healthcheck.** O Compose aguarda o Kafka responder antes de iniciar o
  producer e o Kafka UI.

## O que o pipeline faz hoje e o que fica para depois

O pipeline coleta, publica e expõe os dados em streaming. Os alertas da
proposta de valor do AgroSmart (calor extremo, seca, tempestade) ainda não estão
implementados. Ficam como evolução, junto com um banco de dados de fazendas
(hoje definidas como objetos em `src/agrosmart/farms.py`) e um painel próprio.

## Dados

Clima fornecido pela [Open-Meteo](https://open-meteo.com).