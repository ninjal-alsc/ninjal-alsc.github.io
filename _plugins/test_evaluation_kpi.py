"""Run with python3 _plugins/test_evaluation_kpi.py; no third-party packages."""
import unittest
from evaluation_kpi import aggregate

FACULTY = {"faculty": [
    {"id": "a", "name": "浅原正幸", "start": "2024-08", "aliases": ["Masayuki Asahara", "Asahara, Masayuki"]},
    {"id": "i", "name": "磯野真之介", "start": "2025-04", "end": "2026-05", "aliases": ["Shinnosuke Isono"]},
]}
VENUES = {"international_conference": ["ACL"], "journal": ["Journal"], "other": ["Edited Book"]}

def rec(title, year=2025, month=5, authors=None, venue="ACL", **kw):
    return dict(path=title+".md", title=title, year=year, month=month,
                authors=authors if authors is not None else ["Masayuki Asahara"],
                proceedings_title=venue, **kw)

def run_records(records, as_of="2027-01-01", faculty=FACULTY):
    return aggregate(dict(as_of=as_of, faculty=faculty, venues=VENUES, records=records, first_fy=2024))

class Tests(unittest.TestCase):
    def test_fiscal_and_tenure(self):
        r=run_records([
            rec("pre appointment",2024,7),
            rec("start month",2024,8,["浅原 正幸"]),
            rec("march",2025,3,["Masayuki Asahara"]),
            rec("part time",2025,3,["Shinnosuke Isono"]),
            rec("april",2025,4,["Shinnosuke Isono"]),
            rec("end month",2026,5,["Shinnosuke Isono"]),
            rec("after end",2026,6,["Shinnosuke Isono"]),
            rec("guest only",2026,6,["Guest A"]),
        ])
        self.assertEqual([x["total"] for x in r["years"]],[1,1,2])
        self.assertEqual(r["audit_summary"]["outside_faculty_appointment"],3)
        self.assertEqual(r["audit_summary"]["no_dedicated_faculty"],1)

    def test_types_and_status(self):
        r=run_records([
            rec("conference"), rec("journal",venue="Journal"),
            rec("book",venue="Edited Book"), rec("unknown",venue="Unknown"),
            rec("explicit",venue="Unknown",kpi_type="journal"),
            rec("submitted",kpi_status="submitted"), rec("preprint",kpi_status="preprint"),
            rec("accepted future",2027,3,venue="ACL, accepted"),
            rec("next FY",2027,4,venue="ACL, accepted"),
            rec("future not accepted",2027,3), rec("accepted journal",venue="Journal",kpi_status="accepted"),
            rec("hidden",hidden=True), rec("private",published=False),
        ])
        self.assertEqual(r["cumulative"]["total"],4)
        self.assertEqual(r["cumulative"]["conference"],2)
        self.assertEqual(r["cumulative"]["journal"],2)
        self.assertEqual(r["cumulative"]["accepted"],1)
        self.assertEqual(r["cumulative"]["future_accepted"],1)
        self.assertEqual(r["audit_summary"]["unknown_type"],1)
        self.assertEqual(r["audit_summary"]["not_public"],2)

    def test_dedup_and_coauthors(self):
        r=run_records([
            rec("Same Title",authors=["浅原 正幸","Shinnosuke Isono"],doi="10.9999/example"),
            rec("Same  title",doi="10.9999/example"),
            rec("Same Title",year=2026,month=5),
            rec("Another",authors=["Masayuki Asahara","Shinnosuke Isono"]),
            rec("Unrelated same first name",authors=["Masayuki Other"]),
        ])
        self.assertEqual(r["cumulative"]["total"],2)
        self.assertEqual(r["audit_summary"]["duplicate"],2)
        fy25=r["years"][1]
        self.assertEqual(fy25["total"],2)
        self.assertNotIn("faculty_counts", fy25)
        self.assertTrue(all("faculty" not in e for e in fy25["entries"]))

    def test_explicit_ids_and_conflicting_types(self):
        r=run_records([rec("Title",kpi_id="first"),rec("Title",kpi_id="second"),
                       rec("conflict-a",doi="10.9999/c",venue="ACL"),
                       rec("conflict-b",doi="10.9999/c",venue="Journal")])
        self.assertEqual(r["cumulative"]["total"],2)
        self.assertEqual(r["audit_summary"]["conflicting_duplicate_types"],2)

    def test_bad_data_and_links(self):
        r=run_records([rec("bad month",month=13),rec("bad authors",authors=[]),
                       rec("bad date override",kpi_date="2026-02-99"),
                       rec("unknown status",kpi_status="maybe"),
                       rec("bad url",links=[{"url":"javascript:alert(1)"}]),
                       rec("doi URL",links=[{"label":"doi","url":"https://doi.org/10.9999/test"}])])
        self.assertEqual(r["review_total"],4)
        self.assertEqual(r["cumulative"]["total"],2)
        self.assertTrue(any(e["url"]=="https://doi.org/10.9999/test" for y in r["years"] for e in y["entries"]))
        self.assertFalse(any(e["url"].startswith("javascript:") for y in r["years"] for e in y["entries"]))

    def test_future_new_year(self):
        r=run_records([],as_of="2028-05-01")
        self.assertEqual([y["fy"] for y in r["years"]],[2028,2027,2026,2025,2024])
        self.assertEqual(r["cumulative"]["total"],0)

    def test_events(self):
        def event(title, day, slug=None, **kw):
            slug = slug or title
            return dict(title=title, event_date=day, url="/events/"+slug+"/", path=slug+".md", **kw)
        rows = [
            event("2024年度第1回ハンズオンセミナー","2024-08-20","a"),
            event("2024年度第1回ハンズオンセミナー","2024-08-20","duplicate"),
            event("次世代言語科学研究センター 開所式 & 第1回研究会","2025-03-03","launch"),
            event("2025年度第1回ハンズオンセミナー","2025-07-25","b"),
            event("2026年度第1回ハンズオンセミナー","2026-08-05","c"),
            event("次世代言語科学研究センター第3回研究会","2026-11-11","llu"),
            event("その他の研究会","2025-09-20","other"),
            event("言語学フェス2027","2027-03-27","fest"),
            event("2026年度第2回ハンズオンセミナー","2027-02-20","future"),
            event("2026年度第3回ハンズオンセミナー","2026-12-05","cancel",kpi_event_status="cancelled"),
            event("2026年度第4回ハンズオンセミナー","2026-12-07","scheduled",kpi_event_status="scheduled"),
            event("任意タイトル","2026-12-08","override",kpi_event_type="seminar"),
            event("次世代言語科学研究センター第4回研究会","invalid","bad_date"),
            event("2026年度第5回ハンズオンセミナー","2026-12-15","hidden",hidden=True),
            event("2024年度第0回ハンズオンセミナー","2024-07-31","before_foundation"),
            event("2026年度第6回ハンズオンセミナー","2026-12-20","multi1",kpi_event_id="multi"),
            event("2026年度第6回ハンズオンセミナー","2026-12-21","multi2",kpi_event_id="multi"),
        ]
        r=aggregate(dict(as_of="2027-01-01", faculty=FACULTY, venues=VENUES, records=[], events=rows))
        self.assertEqual([(y["meeting_count"],y["seminar_count"]) for y in r["years"]],[(1,3),(0,1),(1,1)])
        self.assertEqual(r["cumulative"]["meeting_count"],2)
        self.assertEqual(r["cumulative"]["seminar_count"],5)
        self.assertEqual(sorted(a["reason"] for a in r["event_audit"]),["duplicate_event","duplicate_event","invalid_event_date"])

    def test_invalid_roster(self):
        with self.assertRaises(ValueError):
            run_records([],faculty={"faculty":[{"id":"bad","name":"bad","start":"2025-04","end":"2025-03"}]})

if __name__ == "__main__":
    unittest.main(verbosity=2)
