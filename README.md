# 🏭 Industrial IIoT - Motor Telemetry & Machinery Health Monitoring

![Java 21](https://img.shields.io/badge/Java-21-orange?style=for-the-badge&logo=openjdk)
![Spring Boot](https://img.shields.io/badge/Spring_Boot-4.1.x-brightgreen?style=for-the-badge&logo=springboot)
![Docker](https://img.shields.io/badge/Docker-24.0+-blue?style=for-the-badge&logo=docker)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue?style=for-the-badge&logo=postgresql)
![TimescaleDB](https://img.shields.io/badge/TimescaleDB-Hypertable-yellow?style=for-the-badge&logo=timescale)
![Grafana](https://img.shields.io/badge/Grafana-Observability-F46800?style=for-the-badge&logo=grafana&logoColor=white)
![RabbitMQ](https://img.shields.io/badge/RabbitMQ-3.13-orange?style=for-the-badge&logo=rabbitmq)
![MQTT](https://img.shields.io/badge/Eclipse_Mosquitto-2.0-purple?style=for-the-badge&logo=eclipse-ide)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

An **Industrial IoT (IIoT)** platform bridging **industrial electrical monitoring, automation control, and backend software engineering**. Designed to ingest real-time field telemetry from three-phase electric motors, evaluate multi-sensor fault conditions, provide SCADA-style observability with **Grafana**, and support closed-loop actuation and maintenance workflows.

---

## 📌 Architectural Principles

- **Event-Driven Architecture (EDA):** Dual-broker strategy using **Mosquitto (MQTT)** for lightweight field-level telemetry ingestion and actuation commands, and **RabbitMQ (AMQP)** for reliable delivery of critical alerts and maintenance work orders (*Ordens de Serviço*).
- **Control Plane vs. Observability Plane Separation:**
  - **Grafana (Observability / Supervisory Plane):** High-frequency time-series plots, live electrical/mechanical gauges, multi-dimensional alert rules, and communication-loss detection reading directly from TimescaleDB (100% provisioned as code).
  - **Angular (Control & Operational Plane):** Plant asset hierarchy management, dynamic rule configuration, alert acknowledgement, maintenance Kanban (Work Orders), and operator actuation commands.
- **Three-Tier Data Architecture:**
  1. *Configuration & Master Data:* Relational tables (`sectors`, `gateways`, `equipments`, `sensors`, `actuators`, `rule_groups`, `rule_conditions`).
  2. *Current State & Operational:* Fast $O(1)$ equipment health lookup (`equipment_state`), multi-sensor alert snapshots (`alerts`, `alert_sensor_snapshots`), and work orders (`work_orders`).
  3. *Historical Time-Series:* **TimescaleDB Hypertable** (`telemetry_data`) indexed by `(sensor_id, timestamp DESC)` with automated 90-day retention.
- **Clean & Hexagonal Architecture:** Core domain business logic in pure Java decoupled from web, persistence, and messaging frameworks.
- **Quality Assurance:** Unit and controller test suites using **JUnit 5**, **Mockito**, and **Spring MockMvc** (174 tests).
- **Container-First Environment:** Local infrastructure and Grafana provisioning managed via Docker Compose.

---

## 🏗 System Architecture Diagram

```mermaid
flowchart TD
    subgraph edge_sim ["Field / Edge Layer (OT Simulation)"]
        MS["Python Motor Simulator<br/>(3-Phase 5CV 380V Motor — Gateway + Multi-Sensor MQTT)"]
    end

    subgraph msg_broker ["Messaging Broker Layer"]
        MQTT["📡 Mosquitto MQTT Broker (:1883 / WS :9001)<br/>[Telemetry Ingestion & Field Actuation]"]
        RMQ["🐇 RabbitMQ AMQP Broker (:5672 / Mgmt :15672)<br/>[Critical Alerts & Work Orders]"]
    end

    subgraph backend_core ["Backend Core (Spring Boot 4.1 / Java 21 - Clean Architecture)"]
        ING["📥 TelemetryMqttConsumer"]
        INGEST_UC["⚙️ ProcessTelemetryIngestionUseCase"]
        ANOMALY_UC["🔍 ProcessEquipmentAnomaliesUseCase"]
        EVAL_UC["⚡ EvaluateRuleGroupUseCase<br/>(Dynamic Rules Engine: AND / OR)"]
        ALERT_UC["🚨 TriggerAlertUseCase<br/>(Acknowledge / Dismiss Lifecycle)"]
        ACT_UC["🎛️ ExecuteActuationCommandUseCase<br/>(ActuationCommandPublisher Port)"]
        HVAC["🌡️ HVAC Thermal Controller Module"]
    end

    subgraph persistence ["Persistence & Time-Series Layer"]
        PG[("🐘 PostgreSQL 16<br/>(Config, EquipmentState, Alerts, Snapshots, Rules)")]
        TS[("⏱️ TimescaleDB Hypertable<br/>(telemetry_data)")]
        FLY["✈️ Flyway Migrations (V01–V19)"]
    end

    subgraph supervisory_layer ["Web API, Supervisory & Operational Layer"]
        REST["🌐 REST Controllers (/api/v1/*)<br/>+ OpenAPI Specs & GlobalExceptionHandler"]
        SWAGGER["📖 Swagger UI (/swagger-ui.html)"]
        GRAF["📊 Grafana (:3000 — Provisioned as Code)<br/>[Live Telemetry, Gauges, Watchdog & Alerting]"]
        ANG["🅰️ Angular Control Portal<br/>[Assets, Rules, Alerts, Work Orders & Actuation]"]
    end

    MS -->|"1. Publish industry/machinery/{equipCode}"| MQTT
    MQTT -->|"2. Consume Sensor Stream"| ING
    ING --> INGEST_UC
    INGEST_UC -->|"3. Persist Time-Series Readings"| TS
    INGEST_UC -->|"4. Evaluate Anomalies"| ANOMALY_UC
    ANOMALY_UC -->|"5. Run Active RuleGroups"| EVAL_UC
    EVAL_UC -.->|"6. Trigger on Breach"| ALERT_UC
    ALERT_UC -->|"7. Persist Alert + Sensor Snapshots"| PG
    ANOMALY_UC -->|"8. Return HealthStatus"| INGEST_UC
    INGEST_UC -->|"9. Update O(1) EquipmentState"| PG
    FLY -.->|"Schema Versioning"| PG
    ALERT_UC -.->|"10. Publish Critical Event"| RMQ
    EVAL_UC -.->|"11. Closed-Loop AutomationRule"| ACT_UC
    EVAL_UC -.->|"12. Thermal Management Rule"| HVAC
    ACT_UC -->|"13. Publish Command to commandMqttTopic"| MQTT
    HVAC -->|"14. Actuation Command"| MQTT
    REST -->|"15. Invoke Application Use Cases"| backend_core
    SWAGGER -.->|"Interactive API Docs"| REST
    ANG -->|"16. REST + Real-Time Stream"| REST
    TS -->|"SQL Time-Series Queries"| GRAF
    PG -->|"EquipmentState & Alert Annotations"| GRAF
```

> 📖 **Detailed Workflow Diagrams:** For step-by-step sequence diagrams of telemetry ingestion, dynamic rule evaluation, and the alert lifecycle state machine, see [docs/telemetry-and-rules-flow.md](docs/telemetry-and-rules-flow.md).

---

## ⚡ Industrial Electrical & Automation Scope

The telemetry model and supervisory thresholds are based on practical **industrial electrical maintenance and automation** criteria for a **three-phase 5 CV (~3.7 kW), 380 V induction motor**:

| Variable | Sensor Code | Nominal / Operating Range | Warning Threshold | Critical Threshold | Engineering Reference |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Line Voltage** | `VOL-001` | `370 – 390 V` (380 V ±5%) | `< 370 V` / `> 390 V` | `< 365 V` / `> 395 V` | Undervoltage / overvoltage protection band |
| **Phase Current** | `CUR-001` | `6.0 – 8.5 A` | `> 8.5 A` | `> 9.2 A` | Mechanical overload / overcurrent indication |
| **Temperature** | `TEM-001` | `40 – 70 °C` | `> 70 °C` | `> 85 °C` | Winding/housing thermal limit & cooling check |
| **Vibration (RMS)** | `VIB-001` | `0.1 – 1.8 mm/s` | `> 1.8 mm/s` | `> 4.5 mm/s` | **ISO 20816** (Class I machines ≤ 15 kW — Zones A/B/C/D) |

### Operational Reliability Details
- **Communication-Loss Watchdog (Stale-Data Prevention):** Following industrial HMI/SCADA best practices (ISA-101), the supervisory dashboard avoids displaying stale `"Healthy"` states when a motor or gateway stops transmitting. If `equipment_state.updated_at` exceeds **30 seconds** without new telemetry, the panel automatically switches to **`DESCONECTADO` / `OFFLINE`** and the Grafana alert rule transitions to `Alerting` on `NoData`.
- **Multi-Sensor Anomaly Correlation:** Instead of static single-sensor limits, the backend evaluates dynamic `AND` / `OR` rule groups across electrical and mechanical sensors (e.g., high temperature combined with elevated current or vibration) and stores a synchronized snapshot of all sensor values at the exact moment of the fault.

---

## 📊 Grafana Observability & Provisioning as Code

Grafana is fully integrated into `docker-compose.yml` using **Provisioning as Code** (`infra/grafana/`), requiring zero manual setup on a fresh environment:

- **Auto-Provisioned Data Source (`iiot-timescaledb`):** Connects natively to TimescaleDB (`postgres:5432`) inside the Docker network using environment variables (no credentials hardcoded in Git).
- **Motor Health & Telemetry Dashboard (`infra/grafana/dashboards/motor-health-telemetry.json`):**
  - Chained SQL template variables (**Setor ➔ Equipamento**) so a single dashboard scales across multiple plant sectors and motors.
  - Multi-axis time-series panel (Temperature on left Y-axis in °C; Current in A and Vibration in mm/s on right Y-axis) with dashed hazard threshold and database-backed **Alert Annotations**.
  - Live `equipment_state` health status panel with semantic color mappings (`SAUDÁVEL`, `ATENÇÃO`, `CRÍTICO`, `DESCONECTADO`).
  - Voltage stat panel with sparkline + three industrial gauges (Temperature, Current, RMS Vibration).
- **Native Alerting (`infra/grafana/provisioning/alerting/motor-overheating-alert.yml`):** Multi-dimensional alert rule (`Motor Overheating (> 85°C)`) evaluating per `equip_code` every `10s` with a `10s` pending period to prevent transient false positives.

---

## 🗺 Project Milestones & Current Progress

| Milestone | Scope & Objectives | Status |
| :--- | :--- | :---: |
| **Milestone 1** | **Infra & Ingestion Pipeline:** Docker Compose setup (TimescaleDB, Mosquitto, RabbitMQ) + Python Motor Simulator | COMPLETED ✅ |
| **Milestone 2** | **Database & Data Modeling:** TimescaleDB Hypertables, 3-Tier Schema (Config/State/History), Flyway Migrations | COMPLETED ✅ |
| **Milestone 3** | **Core Domain, Clean Architecture & REST API:** Pure Java Domain, Use Cases, Rules Engine, MQTT & RabbitMQ Consumers, REST Controllers, OpenAPI Specs & Global Exception Handling | COMPLETED ✅ |
| **Milestone 3.5** | **Supervisory Observability (Grafana):** Provisioning as Code, TimescaleDB Dashboards, Stale-Data Watchdog & Native Alerting | COMPLETED ✅ |
| **Milestone 4** | **Frontend Control Portal (Angular):** SCADA Shell, Asset Management, Live SSE/WebSockets, Alerts & Work Order Kanban | IN PROGRESS ⏳ |
| **Milestone 5** | **Actuation & Feedback Loop:** Bi-directional MQTT commands (Emergency stop, actuator control) | PLANNED 📋 |
| **Milestone 6** | **HVAC Control & Thermal Module:** Native internal HVAC thermal management engine | PLANNED 📋 |
| **Milestone 7** | **Enterprise Security & Production Readiness:** Spring Security (JWT), Actuator metrics & deployment hardening | PLANNED 📋 |

---

## 🛠 Tech Stack

- **Core Backend:** Java 21 LTS (Virtual Threads), Spring Boot 4.1.x, Spring Web MVC, Spring Data JPA, Jakarta Bean Validation, Flyway DB
- **API Documentation:** SpringDoc OpenAPI 3 / Swagger UI (`specs/` interface-driven documentation)
- **Messaging & Field Protocols:** Eclipse Mosquitto v2 (MQTT / WebSockets), RabbitMQ 3.13 (AMQP + DLQ)
- **Database:** PostgreSQL 16 + **TimescaleDB** (Hypertables)
- **Observability & SCADA Visualization:** **Grafana** (Provisioning as Code, Time Series, Alerting)
- **Testing:** JUnit 5, Mockito, Spring MockMvc (174 unit & controller tests)
- **Control Portal Frontend:** Angular 21, Tailwind CSS *(separate repository: `industrial-iot-frontend`)*
- **Field Simulators:** Python 3.10+, Paho-MQTT 2.x
- **Infrastructure:** Docker, Docker Compose, Git, Linux Mint

---

## 🌐 REST API Endpoints & OpenAPI (Swagger UI)

Once the backend is running, interactive API documentation is available at:
- **Swagger UI:** `http://localhost:8080/swagger-ui.html`
- **OpenAPI JSON Spec:** `http://localhost:8080/v3/api-docs`

All OpenAPI annotations are decoupled from the controller classes via dedicated `*ControllerSpec` interfaces in `infrastructure/web/specs/`, and domain exceptions are translated into standardized `ApiErrorResponse` payloads (`400`, `404`, `409`, `422`) by `GlobalExceptionHandler`.

| Resource Tag | Base Path | Key Operations |
| :--- | :--- | :--- |
| **Users** | `/api/v1/users` | `POST` create user, `GET` list all, `GET /{id}` get by ID, `PUT /{id}` update profile/role/sector |
| **Sectors** | `/api/v1/sectors` | `POST` create sector, `GET` list all, `PUT /{id}` update sector |
| **Gateways** | `/api/v1/gateways` | `POST` register gateway (auto-code), `GET /sector/{sectorId}` list by sector, `PUT /{id}` update gateway |
| **Equipments** | `/api/v1/equipments` | `POST` register equipment (auto-code), `GET /{id}` get details, `PUT /{id}` update status/sector/gateway |
| **Equipment States** | `/api/v1/equipment-states` | `GET` list all $O(1)$ health states, `GET /{equipmentId}` get current health state & latest payload |
| **Sensors** | `/api/v1/sensors` | `POST` register sensor (auto-code), `GET /equipment/{equipmentId}` list by equipment, `PUT /{id}` update sensor |
| **Actuators** | `/api/v1/actuators` | `POST` register actuator (auto-code), `PUT /{id}` update status/topics/equipment |
| **Rule Groups** | `/api/v1/rule-groups` | `POST` create group, `GET /equipment/{equipmentId}`, `PUT /{id}`, `PATCH /{id}/activate`, `POST /{id}/conditions` |
| **Automation Rules** | `/api/v1/automation-rules` | `POST` create closed-loop rule, `PATCH /{id}/toggle`, `POST /{id}/execute` dispatch MQTT command |
| **Alerts** | `/api/v1/alerts` | `GET` list alerts (filter by equipment/status), `POST` trigger alert, `PATCH /{id}/acknowledge`, `PATCH /{id}/dismiss` |
| **Work Orders** | `/api/v1/work-orders` | `POST` create O.S., `PATCH /{id}/assign`, `PATCH /{id}/status`, `PATCH /{id}/close`, `GET /{id}/sheet` printable sheet |

---

## 📡 Telemetry Data Specification

### MQTT Topic Format
`industry/machinery/{equipCode}`

### Sample Payload
```json
{
  "equipCode": "MTR-USI-001",
  "gatewayCode": "GW-USI-001",
  "timestamp": "2026-10-06T00:08:59.324289+00:00",
  "readings": [
    {
      "sensorCode": "VOL-001-MTR-USI-001",
      "value": 382.45
    },
    {
      "sensorCode": "CUR-001-MTR-USI-001",
      "value": 7.82
    },
    {
      "sensorCode": "TEM-001-MTR-USI-001",
      "value": 68.30
    },
    {
      "sensorCode": "VIB-001-MTR-USI-001",
      "value": 1.45
    }
  ]
}
```

---

## 🚀 Getting Started & Local Setup

### 1. Prerequisites
- [Docker & Docker Compose](https://docs.docker.com/get-docker/)
- [Java 21 JDK](https://adoptium.net/)
- [Python 3.10+](https://www.python.org/)

### 2. Clone & Configure Environment
```bash
git clone https://github.com/igorhgds/industrial-iot-backend.git
cd industrial-iot-backend
cp .env.example .env
```
*(Update the passwords in `.env` as needed before starting the containers.)*

### 3. Spin up Infrastructure Containers
Start TimescaleDB, Mosquitto MQTT, RabbitMQ, and Grafana (auto-provisioned):
```bash
docker compose up -d
```

Service endpoints:
- **Grafana Dashboard:** `http://localhost:3000` (Default: `admin` / `admin` — folder **Industrial IIoT**)
- **PostgreSQL / TimescaleDB:** `localhost:5432` (DB: `industrial_iiot_db`)
- **Mosquitto MQTT:** `localhost:1883` (MQTT), `localhost:9001` (WebSockets)
- **RabbitMQ:** `localhost:5672` (AMQP), `http://localhost:15672` (Management Console)

### 4. Run the Spring Boot Backend & Tests
```bash
# Run the application (Swagger UI available at http://localhost:8080/swagger-ui.html)
./mvnw spring-boot:run

# Run the full test suite (174 unit & controller tests)
./mvnw test
```

### 5. Run the Motor Telemetry Simulator
```bash
cd simulators
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python main.py
```
Payloads are published every 3 seconds to `industry/machinery/MTR-USI-001` and become immediately visible on Grafana.

---

## 📂 Repository Project Structure

```
industrial-iot-backend/
├── AGENTS.md                        # Architectural guidelines & developer quick commands
├── docker-compose.yml               # Local stack (TimescaleDB, Mosquitto, RabbitMQ, Grafana)
├── GITHUB_BACKLOG.md                # Milestone tasks & issue specifications
├── docs/                            # Architecture & workflow documentation
│   ├── database-schemav1.dbml       # Database schema specification
│   └── telemetry-and-rules-flow.md  # Detailed Mermaid flows (Ingestion, Rules, Alerts)
├── infra/                           # Infrastructure-as-Code configuration
│   ├── grafana/
│   │   ├── dashboards/
│   │   │   └── motor-health-telemetry.json       # Provisioned Motor SCADA Dashboard
│   │   └── provisioning/
│   │       ├── alerting/
│   │       │   └── motor-overheating-alert.yml   # Multi-dimensional Overheating Alert Rule
│   │       ├── dashboards/
│   │       │   └── dashboard.yml                 # Dashboard file provider
│   │       └── datasources/
│   │           └── datasource.yml                # TimescaleDB Data Source (env-based)
│   └── mosquitto/
│       └── config/
│           └── mosquitto.conf       # Mosquitto listener & WebSocket settings
├── simulators/                      # Python IIoT telemetry simulators
│   ├── main.py                      # Entry point for telemetry publisher
│   ├── motor_simulator.py           # 5CV 380V 3-phase motor telemetry logic
│   └── requirements.txt             # Paho-MQTT dependencies
├── src/                             # Spring Boot application source code
│   ├── main/
│   │   ├── java/henrique/igor/iiot/
│   │   │   ├── application/usecases/ # Clean Architecture Use Cases & Input/Output DTOs
│   │   │   ├── domain/               # Pure Java Entities, Enums, Exceptions, Services, Ports & Repo Interfaces
│   │   │   └── infrastructure/
│   │   │       ├── messaging/        # MQTT/AMQP Consumers, Publishers & Config
│   │   │       ├── persistence/      # JPA Entities, Mappers, Spring Data Repositories & Adapters
│   │   │       └── web/              # REST Controllers, Request/Response DTOs, OpenAPI Specs & GlobalExceptionHandler
│   │   └── resources/
│   │       ├── application.yaml      # Spring Boot configuration
│   │       └── db/migration/         # Flyway SQL migrations (V01–V19)
│   └── test/                         # JUnit 5, Mockito & MockMvc test suites (174 tests)
└── pom.xml                          # Maven dependencies & build setup
```

---

## 📜 Backlog & Sprint Tracking

For a breakdown of user stories, acceptance criteria, and issue specifications, refer to [GITHUB_BACKLOG.md](GITHUB_BACKLOG.md) or visit the [GitHub Project Board](https://github.com/users/igorhgds/projects/5).

---

## 📄 License
This project is licensed under the MIT License - see the LICENSE file for details.
