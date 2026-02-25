"""
RouteGenie — Reminder & Notification Agent
Calculates optimal departure time and generates reminder payloads.
"""

from datetime import datetime, timedelta

from db.schemas import BookingRecord


def generate_reminder(booking: BookingRecord) -> dict:
    """
    Generate a reminder / notification payload for a booking.
    Simulates WhatsApp / Telegram notification.
    """
    option = booking.option
    departure = booking.departure_time or (datetime.now() + timedelta(hours=1))

    # Reminder times
    reminder_30 = departure - timedelta(minutes=30)
    reminder_15 = departure - timedelta(minutes=15)

    # Build message
    mode_emoji = {
        "Uber": "🚕",
        "Ola": "🚕",
        "Mumbai Metro": "🚇",
        "BEST": "🚌",
        "Indian Railways": "🚂",
        "Metro + Auto": "🚇🛺",
    }.get(option.provider, "🚗")

    message = (
        f"{mode_emoji} **RouteGenie Reminder**\n\n"
        f"📍 Your {option.provider} {option.sub_type} is scheduled!\n\n"
        f"🕐 Depart at: {departure.strftime('%I:%M %p')}\n"
        f"💰 Estimated Cost: ₹{option.estimated_cost:.0f}\n"
        f"⏱ Travel Time: ~{option.estimated_time_minutes:.0f} min\n"
        f"📋 Booking ID: {booking.booking_id}\n"
    )

    if option.segments:
        message += "\n📝 **Trip Steps:**\n"
        for i, seg in enumerate(option.segments, 1):
            message += f"  {i}. {seg.instruction} (~{seg.duration_minutes:.0f} min)\n"

    if option.surge_multiplier > 1.2:
        message += f"\n⚡ Note: Surge pricing at {option.surge_multiplier}x\n"

    message += f"\n✅ Status: {booking.status.upper()}"

    return {
        "booking_id": booking.booking_id,
        "channel": "whatsapp",  # simulated
        "reminders": [
            {
                "time": reminder_30.isoformat(),
                "label": "30 minutes before departure",
                "type": "advance_notice",
            },
            {
                "time": reminder_15.isoformat(),
                "label": "15 minutes — time to leave!",
                "type": "departure_alert",
            },
        ],
        "message": message,
        "departure_time": departure.isoformat(),
        "provider": option.provider,
        "estimated_cost": option.estimated_cost,
    }
