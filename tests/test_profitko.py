import datetime
import unittest

from schedules.profitko import GYM, parse_schedule


class ProfitkoScheduleParserTests(unittest.TestCase):
    def test_parses_reservanto_appointment_groups_across_new_year(self):
        html = """
        <div class="appointment-list-group">
          <div class="appointment-list-group-header">
            <h3>Středa</h3><span>30. 12.</span>
          </div>
          <div class="appointment-list-group-appointment">
            <div class="appointment-list-group-appointment-time">16:30</div>
            <div class="appointment-list-group-appointment-info">
              <h4>Core training</h4><div>Trainer One</div>
              <div class="appointment-list-group-appointment-availability">7/10</div>
            </div>
            <div class="appointment-list-group-appointment-right-pane"><div>1h</div></div>
          </div>
        </div>
        <div class="appointment-list-group">
          <div class="appointment-list-group-header">
            <h3>Friday</h3><span>01. 01.</span>
          </div>
          <div class="appointment-list-group-appointment">
            <div class="appointment-list-group-appointment-time">09:15</div>
            <div class="appointment-list-group-appointment-info">
              <h4>Skills</h4><div>Trainer Two</div>
              <div class="appointment-list-group-appointment-availability">3/12</div>
            </div>
            <div class="appointment-list-group-appointment-right-pane"><div>1h 30m</div></div>
          </div>
        </div>
        <div class="appointment-list-group">
          <div class="appointment-list-group-header">
            <h3>Saturday</h3><span>02. 01.</span>
          </div>
          <div class="appointment-list-group-appointment">
            <div class="appointment-list-group-appointment-time">10:00</div>
            <div class="appointment-list-group-appointment-info">
              <h4>Mobility</h4><div>Trainer Three</div>
              <div class="appointment-list-group-appointment-availability">4/14</div>
            </div>
            <div class="appointment-list-group-appointment-right-pane"><div>55m</div></div>
          </div>
        </div>
        """

        self.assertEqual(
            [
                {
                    "date": "30.12.2026",
                    "gym": GYM,
                    "lessons": [
                        {
                            "name": "Core training",
                            "time": "16:30-17:30",
                            "trainer": "Trainer One",
                            "spots": "7/10",
                        }
                    ],
                },
                {
                    "date": "02.01.2027",
                    "gym": GYM,
                    "lessons": [
                        {
                            "name": "Mobility",
                            "time": "10:00-10:55",
                            "trainer": "Trainer Three",
                            "spots": "4/14",
                        }
                    ],
                },
            ],
            parse_schedule(html, datetime.date(2026, 12, 28)),
        )


if __name__ == "__main__":
    unittest.main()