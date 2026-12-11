"""Tiny API payloads so ingestion can be demonstrated without the network."""

ARXIV_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"
      xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/"
      xmlns:arxiv="http://arxiv.org/schemas/atom">
  <opensearch:totalResults>2</opensearch:totalResults>
  <entry>
    <id>http://arxiv.org/abs/2401.00001v1</id>
    <title>Wafer map defect pattern recognition
for yield learning</title>
    <summary>A survey of spatial defect signatures on semiconductor wafers.</summary>
    <published>2024-01-02T00:00:00Z</published>
    <author><name>A. Chen</name></author>
    <author><name>R. Patel</name></author>
    <category term="cs.CV"/>
    <category term="eess.SP"/>
    <arxiv:primary_category term="cs.CV"/>
  </entry>
  <entry>
    <id>http://arxiv.org/abs/2401.00002v1</id>
    <title>Chamber matching for etch yield excursions</title>
    <summary>Commonality analysis across tool chambers after a yield drop.</summary>
    <published>2024-01-03T00:00:00Z</published>
    <author><name>M. Okonkwo</name></author>
    <category term="cs.LG"/>
    <arxiv:primary_category term="cs.LG"/>
  </entry>
</feed>
"""

EDGAR_JSON = {
    "cik": "1046179",
    "name": "Taiwan Semiconductor Manufacturing Co Ltd",
    "filings": {
        "recent": {
            "accessionNumber": ["0001046179-24-000001", "0001046179-24-000002", "0001046179-23-000099"],
            "filingDate": ["2024-04-18", "2024-03-01", "2023-11-12"],
            "form": ["20-F", "6-K", "4"],
            "primaryDocument": ["tsm-20f.htm", "tsm-6k.htm", "form4.xml"],
        }
    },
}

WORLDBANK_JSON = [
    {"page": 1, "pages": 1, "per_page": 500, "total": 2},
    [
        {
            "country": {"value": "Kenya"},
            "countryiso3code": "KEN",
            "indicator": {"id": "FX.OWN.TOTL.ZS"},
            "date": "2021",
            "value": 79.2,
        },
        {
            "country": {"value": "India"},
            "countryiso3code": "IND",
            "indicator": {"id": "FX.OWN.TOTL.ZS"},
            "date": "2021",
            "value": 77.5,
        },
    ],
]

WORLDBANK_XML = b"""<?xml version="1.0" encoding="utf-8"?>
<wb:data xmlns:wb="http://www.worldbank.org" page="1" pages="1">
  <wb:data>
    <wb:indicator id="FX.OWN.TOTL.ZS">Account ownership</wb:indicator>
    <wb:country id="KE">Kenya</wb:country>
    <wb:countryiso3code>KEN</wb:countryiso3code>
    <wb:date>2021</wb:date>
    <wb:value>79.2</wb:value>
  </wb:data>
  <wb:data>
    <wb:indicator id="FX.OWN.TOTL.ZS">Account ownership</wb:indicator>
    <wb:country id="IN">India</wb:country>
    <wb:countryiso3code>IND</wb:countryiso3code>
    <wb:date>2021</wb:date>
    <wb:value>77.5</wb:value>
  </wb:data>
</wb:data>
"""
