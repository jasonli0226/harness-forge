from rooms import RoomCalendar


def test_back_to_back_bookings():
    cal = RoomCalendar()
    cal.book("Orion", "09:00", "10:00", "ana")
    cal.book("Orion", "10:00", "11:00", "ben")
    assert len(cal.bookings("Orion")) == 2
