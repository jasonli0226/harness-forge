import pytest

from rooms import BookingConflict, RoomCalendar


def test_booking_that_ends_when_another_starts():
    cal = RoomCalendar()
    cal.book("Orion", "10:00", "11:00", "ana")
    cal.book("Orion", "09:00", "10:00", "ben")
    assert [b.owner for b in cal.bookings("Orion")] == ["ben", "ana"]


def test_slot_squeezed_between_two_bookings():
    cal = RoomCalendar()
    cal.book("Orion", "09:00", "10:00", "ana")
    cal.book("Orion", "11:00", "12:00", "ben")
    cal.book("Orion", "10:00", "11:00", "cy")
    assert len(cal.bookings("Orion")) == 3


def test_is_free_right_after_a_booking():
    cal = RoomCalendar()
    cal.book("Orion", "09:00", "10:00", "ana")
    assert cal.is_free("Orion", "10:00", "10:30")
    assert cal.is_free("Orion", "08:00", "09:00")
    assert not cal.is_free("Orion", "09:59", "10:30")


def test_free_slots_next_to_bookings():
    cal = RoomCalendar()
    cal.book("Orion", "10:00", "11:00", "ana")
    assert cal.free_slots("Orion", "08:00", "13:00", 60) == ["08:00", "09:00", "11:00", "12:00"]


def test_real_overlap_still_rejected():
    cal = RoomCalendar()
    cal.book("Orion", "09:00", "10:00", "ana")
    with pytest.raises(BookingConflict):
        cal.book("Orion", "08:30", "09:01", "ben")
