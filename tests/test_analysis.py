"""Regression checks using artificial inputs kept in temporary directories."""
import csv
from datetime import timedelta
from pathlib import Path
import tempfile
import unittest

import pandas as pd

from src.forecast import backtest, forecast_date, observations
from src.wim import highlight, read_wim

HEADER = ["timestamp","station_id","direction","lane","vehicle_class","gross_weight","truck_count","weighed_count"]


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "cells.csv"

    def save(self, header, rows):
        with self.path.open("w") as fp:
            writer = csv.writer(fp)
            writer.writerow(header)
            writer.writerows(rows)

    def test_weighted_means_mix_and_dst(self):
        hours = pd.date_range("2024-03-04","2024-03-18",freq="h",tz="America/Los_Angeles",inclusive="left")
        rows = []
        for hour in hours:
            second = hour.day >= 11
            for cls, n, weight in [(5,8 if second else 2,10000),(9,4 if second else 8,40000)]:
                rows.append([hour.isoformat(),"001","N",1,cls,weight,n,n])
        self.save(HEADER, rows)
        weeks,_ = read_wim([self.path],"1","lb",{},{"N:1"})
        self.assertEqual([w["count"] for w in weeks],[1670,2016])
        self.assertEqual([w["weight"] for w in weeks],[34000,20000])
        event = highlight(weeks)
        self.assertEqual(event["class_adjusted_lb"],0)
        self.assertEqual(event["direction_adjusted_lb"],-14000)
        self.assertEqual(event["coverage"],[1.,1.])
        self.save(HEADER,rows+rows[:1])
        with self.assertRaisesRegex(ValueError,"overlapping"):
            read_wim([self.path],"1","lb",{},set())

    def test_gaps_invalid_weights_and_passages(self):
        self.save(HEADER[:6]+["record_id"],[
            ["2024-11-03T01:00:00-07:00","1","NB",1,9,1000,"a"],
            ["2024-11-03T01:00:00-08:00","1","NB",1,9,"","b"],
            ["2024-11-12 14:00","1","NB",1,4,2000,"c"],
            ["2024-11-12 14:00","27","NB",1,9,3000,"d"]])
        w,a=read_wim([self.path],"1","kg",{},{"N:1","S:1"})
        self.assertEqual(a["station_rows"],3)
        self.assertEqual((w[0]["count"],w[0]["weighed"],w[1]["count"]),(2,1,None))
        self.assertAlmostEqual(w[0]["weight"],2204.62262185)
        self.assertEqual(w[0]["coverage"],0)
        self.assertIsNone(highlight(w))


class ForecastTests(unittest.TestCase):
    def setUp(self):
        self.port,self.weeks,self.avail=[],[],{}
        for i,p in enumerate(pd.period_range("2021-01","2025-12",freq="M")):
            week=forecast_date(p)-timedelta(days=8)
            self.weeks.append(dict(week=week.isoformat(),eligible=True,count=15+i,weight=43+i%6))
            self.avail[week]=week+timedelta(days=7)
            self.port.append(dict(month=str(p), released_on=((p+1).start_time.date()+timedelta(days=10)).isoformat(),
                                  loaded_import_teu=600+i%9))

    def test_same_dates_no_future_values(self):
        result=backtest(self.weeks,self.port,self.avail,True,"2025-01")
        pred=result["predictions"]
        self.assertEqual(len(pred),12)
        self.assertEqual(len(result["scores"]),3)
        prev=pred[0]
        self.assertEqual(prev["persistence"],self.port[-13]["loaded_import_teu"])
        for p in pred:
            self.assertLessEqual(p["week_available_on"],p["origin"])
            self.assertLessEqual(p["prior_released_on"],p["origin"])
            self.assertGreater(p["released_on"],p["origin"])
        self.port[-12]["loaded_import_teu"]+=1000
        changed=backtest(self.weeks,self.port,self.avail,True,"2025-01")["predictions"][0]
        self.assertEqual([prev[k] for k in ("persistence","counts","weights")],
                         [changed[k] for k in ("persistence","counts","weights")])

    def test_delay_missingness_and_overlap(self):
        week=list(self.avail)[-1]
        self.avail[week]=week+timedelta(days=10)
        self.port[-3]["released_on"]="2026-01-01"
        pairs=observations(self.weeks,self.port,self.avail)
        self.assertNotIn("2025-11",[r["month"] for r in pairs])
        self.assertNotIn("2025-12",[r["month"] for r in pairs])
        self.assertEqual(len(backtest(self.weeks,self.port,self.avail,True,"2025-01")["predictions"]),10)
        self.assertFalse(backtest(self.weeks[-18:],self.port,self.avail,True,"2025-01")["scores"])
        self.assertFalse(backtest(self.weeks,self.port,self.avail,False,"2025-01")["scores"])
