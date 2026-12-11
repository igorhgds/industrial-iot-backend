import threading
import time

from motor_simulator import MotorSimulator


def build_simulators() -> list[MotorSimulator]:
    """Build 3 industrial 5CV/380V motors with distinct operating profiles."""
    return [
        # 1. Setor Usinagem — Operação nominal saudável
        MotorSimulator(
            equip_code="MTR-USI-001",
            gateway_code="GW-USI-001",
            voltage_range=(374.0, 386.0),
            current_range=(6.8, 8.1),
            temperature_range=(52.0, 66.0),
            vibration_range=(0.4, 1.4),
            interval_seconds=3,
            profile_name="Usinagem | Operação Nominal Saudável",
        ),
        # 2. Setor Usinagem — Desgaste de rolamento / vibração elevada (ISO 20816 Zonas C/D)
        MotorSimulator(
            equip_code="MTR-USI-002",
            gateway_code="GW-USI-001",
            voltage_range=(372.0, 388.0),
            current_range=(7.8, 8.9),
            temperature_range=(66.0, 77.0),
            vibration_range=(2.2, 4.8),
            interval_seconds=3,
            profile_name="Usinagem | Vibração Elevada (ISO 20816)",
        ),
        # 3. Setor Estamparia — Sobrecarga elétrica e térmica (> 85°C)
        MotorSimulator(
            equip_code="MTR-EST-001",
            gateway_code="GW-EST-001",
            voltage_range=(362.0, 398.0),
            current_range=(8.4, 9.6),
            temperature_range=(78.0, 94.0),
            vibration_range=(1.5, 3.2),
            interval_seconds=3,
            profile_name="Estamparia | Sobrecarga Térmica e Elétrica",
        ),
    ]


def main():
    simulators = build_simulators()
    stop_event = threading.Event()
    threads: list[threading.Thread] = []

    print(f"[PlantSimulator] Launching {len(simulators)} concurrent motor simulators (Ctrl+C to stop)...")

    for index, simulator in enumerate(simulators):
        thread = threading.Thread(
            target=simulator.start,
            args=(stop_event,),
            name=f"sim-{simulator.equipment_code}",
            daemon=False,
        )
        threads.append(thread)
        thread.start()
        # Small stagger so MQTT publishes are spread cleanly across each 3s window
        if index < len(simulators) - 1:
            time.sleep(0.5)

    try:
        while any(thread.is_alive() for thread in threads):
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\n[PlantSimulator] Shutdown signal received. Stopping all motor simulators...")
        stop_event.set()
        for thread in threads:
            thread.join(timeout=5)
        print("[PlantSimulator] All simulators stopped cleanly.")


if __name__ == "__main__":
    main()
