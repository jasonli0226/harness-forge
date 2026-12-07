import pytest

from rooms import BookingConflict, RoomCalendar, parse_time


def test_parse_time():
    assert parse_time("09:30") == 570


def test_overlapping_booking_rejected():
    cal = RoomCalendar()
    cal.book("Orion", "09:00", "10:00", "ana")
    with pytest.raises(BookingConflict):
        cal.book("Orion", "09:30", "10:30", "ben")


def test_other_room_is_independent():
    cal = RoomCalendar()
    cal.book("Orion", "09:00", "10:00", "ana")
    cal.book("Vega", "09:00", "10:00", "ben")
    assert len(cal.bookings("Vega")) == 1
