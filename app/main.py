import sys
from pathlib import Path
from pprint import pprint

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.controllers.event_controller import (
    get_events_controller,
    sync_all_calendar_events_controller,
)


def print_step(title: str) -> None:
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def print_response(response: dict) -> None:
    print(f"Success : {response.get('success')}")
    print(f"Message : {response.get('message')}")
    print("Data    :")
    pprint(response.get("data"))
    _print_hint_for_common_errors(response)


def print_events_summary(events: list) -> None:
    if not isinstance(events, list):
        print("Event data is not available yet.")
        return

    if not events:
        print("No events found.")
        return

    for event in events:
        if not isinstance(event, dict):
            print(f"Unexpected event format: {event}")
            continue

        print("-" * 70)
        print(f"ID              : {event.get('id')}")
        print(f"Title           : {event.get('title')}")
        print(f"Start           : {event.get('start_time')}")
        print(f"End             : {event.get('end_time')}")
        print(f"Google Event ID : {event.get('google_event_id')}")
        print(f"Outlook Event ID: {event.get('outlook_event_id')}")


def main() -> None:
    print_step("Calendar Sync Runner")
    print("Flow demo: initial sync, edit event di kalender, lalu on-demand sync.")

    print_step("Step 1 - Initial Sync")
    first_sync_response = sync_all_calendar_events_controller()
    print_response(first_sync_response)

    print_step("Step 2 - Current Schedules")
    before_response = get_events_controller()
    print_response(before_response)
    print("\nReadable summary:")
    print_events_summary(before_response.get("data", []))

    print_step("Step 3 - Edit Schedule Manually")
    print("Silakan buat atau edit jadwal langsung di Google Calendar / Outlook Calendar.")
    input("Setelah selesai, tekan Enter untuk trigger on-demand sync...")

    print_step("Step 4 - On-Demand Sync")
    second_sync_response = sync_all_calendar_events_controller()
    print_response(second_sync_response)

    print_step("Step 5 - Updated Schedules")
    after_response = get_events_controller()
    print_response(after_response)
    print("\nReadable summary:")
    print_events_summary(after_response.get("data", []))


def _print_hint_for_common_errors(response: dict) -> None:
    data = response.get("data")
    if not isinstance(data, dict):
        return

    error_message = _collect_error_messages(data)
    if "Can't connect to MySQL server" in error_message:
        print(
            "\nHint    : MySQL belum aktif atau konfigurasi DB di file .env belum sesuai."
        )
        print("          Jalankan MySQL lalu buat database sesuai DB_NAME.")
    if "GOOGLE_CLIENT_ID belum diisi" in error_message:
        print("\nHint    : Isi konfigurasi OAuth Google di file .env terlebih dahulu.")
    if "OUTLOOK_CLIENT_ID belum diisi" in error_message:
        print("\nHint    : Isi konfigurasi OAuth Outlook di file .env terlebih dahulu.")


def _collect_error_messages(data) -> str:
    if isinstance(data, dict):
        parts = []
        for value in data.values():
            parts.append(_collect_error_messages(value))
        return " ".join(part for part in parts if part)

    if isinstance(data, list):
        return " ".join(_collect_error_messages(item) for item in data)

    return str(data)


if __name__ == "__main__":
    main()
