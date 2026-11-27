# Municipal coverage

Snapshot assembled 2026-11-27. Dates below are the first and last qualifying records in each published source. A city may have internal gaps.

| City | First request | Latest request | Requests | Mapped | Unmapped |
|---|---|---|---:|---:|---:|
| Baltimore, MD | 2009-12-31 | 2026-11-25 | 145,183 | 145,091 | 92 |
| Boston, MA | 2011-07-01 | 2026-11-26 | 51,803 | 51,182 | 621 |
| Buffalo, NY | 2008-07-29 | 2026-11-26 | 37,239 | 35,674 | 1,565 |
| Cambridge, MA | 2016-01-07 | 2026-11-23 | 4,898 | 4,898 | 0 |
| Chicago, IL | 1999-11-29 | 2026-11-26 | 674,990 | 674,606 | 384 |
| Cincinnati, OH | 2006-07-10 | 2026-11-25 | 5,274 | 5,274 | 0 |
| Detroit, MI | 2017-06-14 | 2026-11-25 | 27,177 | 27,177 | 0 |
| Evanston, IL | 2014-01-09 | 2022-02-22 | 4,169 | 4,164 | 5 |
| Hartford, CT | 2015-07-06 | 2026-11-02 | 2,070 | 2,035 | 35 |
| Kansas City, MO | 2007-01-04 | 2026-11-20 | 11,501 | 11,146 | 355 |
| New Orleans, LA | 2013-05-08 | 2026-11-23 | 6,522 | 6,500 | 22 |
| New York, NY | 2010-01-01 | 2026-11-26 | 458,445 | 455,194 | 3,251 |
| Norfolk, VA | 2019-10-02 | 2026-11-24 | 2,012 | 0 | 2,012 |
| Pittsburgh, PA | 2015-04-30 | 2026-11-24 | 8,465 | 8,384 | 81 |
| San Francisco, CA | 2010-01-26 | 2026-11-25 | 5,746 | 4,645 | 1,101 |
| Somerville, MA | 2015-07-04 | 2026-11-23 | 12,728 | 0 | 12,728 |
| Washington, DC | 2013-05-23 | 2026-11-26 | 129,717 | 129,717 | 0 |

## Sources and inclusion rules

**Baltimore, MD.** Resident service categories include HCD-Rodents, SW-Rat Rubout and SW-Rat Rubout Follow-up. Each follow-up with its own 311 ticket is a separate service request. Proactive city treatments and alley work orders are excluded. Dates use Baltimore local time. [Open Baltimore · 311 Customer Service Requests](<https://data.baltimorecity.gov/search?q=311%20Customer%20Service%20Requests>)

**Boston, MA.** Annual legacy 311 files include Rodent Activity and Rat Bite. The new system includes Rat Activity. Mouse-only and general pest requests are excluded. Distinct city case IDs are retained during the system transition. [Analyze Boston · 311 Service Requests](<https://data.boston.gov/dataset/311-service-requests>)

**Buffalo, NY.** Includes the July 2008 to May 2024 archive (https://data.buffalony.gov/d/whkc-e5vr) and its successor. Current duplicate-flagged cases and archival generic pest cases are excluded. Species is unspecified. [Open Data Buffalo 311 Service Requests](<https://data.buffalony.gov/d/3tj7-3tdz>)

**Cambridge, MA.** Uses the Rodent Sighting category and identically titled uncategorized tickets. Species is unspecified. [Cambridge Commonwealth Connect Service Requests](<https://data.cambridgema.gov/d/2z9k-mv9g>)

**Chicago, IL.** The historical baiting archive (97t6-zrhs) and nonlegacy 311 cases (v6vf-nfxy) use different request numbers. Excludes records the city marked duplicate. There is a gap between feeds around the 2018–19 changeover. Baiting requests describe a service. [Chicago Data Portal · 311 and historical rodent baiting](<https://data.cityofchicago.org/d/v6vf-nfxy>)

**Cincinnati, OH.** Includes rat service codes and specifically labeled rodent complaints in food, restaurant and school settings. Mouse-only and mixed insect reports are excluded. [Cincinnati 311 (Non-Emergency) Service Requests](<https://data.cincinnati-oh.gov/d/gcej-gmiw>)

**Detroit, MI.** Municipal Improve Detroit requests labeled Rodent Extermination. Service requests may cover rodents other than rats. [City of Detroit · Improve Detroit issues](<https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/improve_detroit/FeatureServer/0>)

**Evanston, IL.** Historical city archive. Separates the original Dead Rodent-Rat and Rodents- Rats request types. The archive stops in 2022 and cannot support a present-day trend. [City of Evanston · 311 Service Requests (2013 to 2022)](<https://services3.arcgis.com/RVAJnWJd9M0xRdYG/arcgis/rest/services/311_Service_Requests_(2013_to_2022)/FeatureServer/0>)

**Hartford, CT.** Annual layers of externally reported rodent complaints. Uses the city record number across layers and the published opened date. Geometry comes directly from the city layer. [City of Hartford · Service Requests](<https://utility.arcgis.com/usrsvcs/servers/fa056981accc4bb993ff2f85573bf7dd/rest/services/Service_Requests_2015_to_Current/FeatureServer>)

**Kansas City, MO.** Includes historic rat treatment and education requests (https://data.kcmo.org/d/7at3-sxhp) and the successor's Rats subtype. No matching archived records were found between June 2015 and the modern system's March 2021 start. [Kansas City 311 Call Center Reported Issues and historic Service Requests](<https://data.kcmo.org/d/d4px-6rwg>)

**New Orleans, LA.** Includes the historic 2012–2018 system (https://data.nola.gov/d/3iz8-nghx). Migrated tickets retain their original dates and categories rather than the replacement system's 2019 import dates. Current complaint reasons distinguish rats from the combined mice and rats category. [New Orleans 311 OPCD Calls and historic 311 calls](<https://data.nola.gov/d/2jgv-pqrq>)

**New York, NY.** Combines the 2010–2019 archive (76ig-c548) and 2020 onward (erm2-nwe9). Source category Rodent, excluding mouse-only sightings. Rat Sighting is a separate filter. Other descriptors include conditions that attract rodents. [NYC Open Data · 311 service requests](<https://data.cityofnewyork.us/d/erm2-nwe9>)

**Norfolk, VA.** Rat Observed and Potential Rat Harborage have separate labels. Source provides address text without coordinates. Reports are included in totals and CSV without invented map points. [City of Norfolk · MyNorfolk service requests](<https://data.norfolk.gov/resource/nbyu-xjez.json>)

**Pittsburgh, PA.** Includes the city's Rodent Control subject. Public coordinates may be rounded or withheld. [City of Pittsburgh 311 Data, Western Pennsylvania Regional Data Center](<https://data.wprdc.org/dataset/pittsburgh-311-data>)

**San Francisco, CA.** The city combines rodent and insect infestations in one building complaint subtype. Every record here is labeled mixed. Selecting rat sightings excludes these cases. [DataSF · 311 Cases](<https://data.sfgov.org/resource/vw6y-z8j6.json>)

**Somerville, MA.** Includes Rats, assistance program requests and school rodent control. General program inquiries are excluded. No point coordinates are published. Included in totals and CSV. [City of Somerville · 311 Service, Information, and Feedback Requests](<https://data.somervillema.gov/resource/4pyi-uqq6.json>)

**Washington, DC.** Annual layers only, with rodent in the municipal service description. The 90-day and fiscal-year views repeat annual cases and are excluded. Includes inspection, treatment and vector-control requests. [Open Data DC · Annual 311 City Service Requests](<https://maps2.dcgis.dc.gov/dcgis/rest/services/DCGIS_DATA/ServiceRequests/MapServer>)
