"""City adapters. Each query selects only municipal case IDs, categories, dates and geometry."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import re

from sources_common import get_json, socrata

NY = 'https://data.cityofnewyork.us'
CHI = 'https://data.cityofchicago.org'
SF = 'https://data.sfgov.org/resource/vw6y-z8j6.json'
DC = 'https://maps2.dcgis.dc.gov/dcgis/rest/services/DCGIS_DATA/ServiceRequests/MapServer'
DET = 'https://services2.arcgis.com/qvkbeam7Wirps6zC/arcgis/rest/services/improve_detroit/FeatureServer/0'
HART = 'https://utility.arcgis.com/usrsvcs/servers/fa056981accc4bb993ff2f85573bf7dd/rest/services/Service_Requests_2015_to_Current/FeatureServer'
SOM = 'https://data.somervillema.gov/resource/4pyi-uqq6.json'
NOR = 'https://data.norfolk.gov/resource/nbyu-xjez.json'


def new_york():
    for dataset in ['76ig-c548','erm2-nwe9']:
        url = f'{NY}/resource/{dataset}.json'
        where = "complaint_type='Rodent' AND (descriptor IS NULL OR descriptor!='Mouse Sighting')"
        for row in socrata(url, select='unique_key,created_date,latitude,longitude,complaint_type,descriptor',
                           where=where, order='unique_key'):
            label = row.get('descriptor','')
            kind = {'Rat Sighting':'Rat sighting','Signs of Rodents':'Signs of rodents'}.get(label,'Rodent complaint')
            yield [row['unique_key'],row['created_date'][:10],row.get('latitude'),row.get('longitude'),
                   ' / '.join(filter(None,[row['complaint_type'],label])),kind]


def chicago():
    datasets = [
        ('97t6-zrhs','service_request_number','creation_date','type_of_service_request',
         "status in ('Open','Completed')"),
        ('v6vf-nfxy','sr_number','created_date','sr_type',
         "sr_type='Rodent Baiting/Rat Complaint' AND duplicate=false AND legacy_record=false"),
    ]
    for dataset, key, created, category, where in datasets:
        for row in socrata(f'{CHI}/resource/{dataset}.json',
                           select=','.join([key,created,category,'latitude','longitude']),
                           where=where, order=key):
            yield [row[key],row[created][:10],row.get('latitude'),row.get('longitude'),row[category],'Rat service']


def san_francisco():
    for row in socrata(SF,select='service_request_id,requested_datetime,lat,long,service_subtype,service_details',
                       where="service_subtype in ('Building - Infestation_Rodent_Insect','infestation_rodent_insect')",
                       order='service_request_id'):
        yield [row['service_request_id'],row['requested_datetime'][:10],row.get('lat'),row.get('long'),
               ' / '.join(filter(None,[row['service_subtype'],row.get('service_details')])), 'Mixed rodent/pest complaint']


def arc_records(layer, where, fields, with_shape=False):
    query = layer + '/query'
    ids = get_json(query,{'f':'json','where':where,'returnIdsOnly':'true'}).get('objectIds') or []
    # ID batches also work on legacy layers which lack offset pagination. Validate 
    # completeness against the OID list so server transfer limits cannot silently truncate.
    def fetch_batch(given):
        answer = get_json(query,{'f':'json','objectIds':','.join(map(str,given)),
                                 'outFields':','.join(fields),'returnGeometry':str(with_shape).lower(),'outSR':4326},post=True)
        features = answer['features']
        if answer.get('exceededTransferLimit') or len(features)!=len(given):
            if len(given)==1:
                raise ValueError(f'ArcGIS missing object ID in {layer}: {given}')
            middle=len(given)//2
            return fetch_batch(given[:middle])+fetch_batch(given[middle:])
        return features
    batches = [ids[i:i+250] for i in range(0,len(ids),250)]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for batch in pool.map(fetch_batch,batches):
            yield from batch


def arc_day(value, zone):
    if isinstance(value,str):
        if re.match(r'^\d{4}-\d{2}-\d{2}',value):
            return value[:10]
        return datetime.strptime(value.split()[0],'%m/%d/%Y').date().isoformat()
    return datetime.fromtimestamp(value/1000,timezone.utc).astimezone(ZoneInfo(zone)).date().isoformat()


def washington():
    layers = get_json(DC,{'f':'json'})['layers']
    for layer in layers:
        if not re.fullmatch(r'All Service Requests - \d{4}', layer['name']):
            continue
        fields = ['SERVICEREQUESTID','ADDDATE','LATITUDE','LONGITUDE','SERVICECODEDESCRIPTION']
        for feature in arc_records(f'{DC}/{layer["id"]}',"UPPER(SERVICECODEDESCRIPTION) LIKE '%RODENT%'",fields):
            row=feature['attributes']
            yield [row['SERVICEREQUESTID'],arc_day(row['ADDDATE'],'America/New_York'),row.get('LATITUDE'),
                   row.get('LONGITUDE'),row['SERVICECODEDESCRIPTION'],'Rodent service']


def detroit():
    for feature in arc_records(DET,"request_type='Rodent Extermination'",
                               ['issue_id','created_at','latitude','longitude','request_type']):
        row=feature['attributes']
        yield [str(row['issue_id']),arc_day(row['created_at'],'America/Detroit'),row.get('latitude'),
               row.get('longitude'),row['request_type'],'Rodent service']


def hartford():
    for layer in get_json(HART,{'f':'json'})['layers']:
        url=f'{HART}/{layer["id"]}'
        fields=['USER_Record_Number','USER_Opened_Date','USER_Record_Type']
        for feature in arc_records(url,"UPPER(USER_Record_Type) LIKE '%EXTERNAL RODENT COMPLAINT%'",fields,True):
            row=feature['attributes']
            point=feature.get('geometry') or {}
            yield [row['USER_Record_Number'],arc_day(row['USER_Opened_Date'],'UTC'),
                   point.get('y'),point.get('x'),row['USER_Record_Type'],'Rodent complaint']


def somerville():
    # General program inquiries are excluded. The city provides ward/block, but no exact point.
    for r in socrata(SOM,select='id,date_created,type',where="type in ('Rats','Rodent Assistance Program request','School Rodent Control ')",order='id'):
        kind='Rodent service' if r['type']!='Rats' else 'Rodent complaint'
        yield [r['id'],r['date_created'][:10],None,None,r['type'],kind]


def norfolk():
    for r in socrata(NOR,select='service_request_number,creation_date,service_request_type',
                     where="service_request_type in ('Rat Observed','Potential Rat Harborage')",order='service_request_number'):
        typ=r['service_request_type']
        yield [r['service_request_number'],r['creation_date'][:10],None,None,typ,
               'Rat sighting' if typ=='Rat Observed' else 'Rodent complaint']


EVANSTON = 'https://services3.arcgis.com/RVAJnWJd9M0xRdYG/arcgis/rest/services/311_Service_Requests_(2013_to_2022)/FeatureServer/0'


def evanston():
    fields = ['ID','Title','Date_Created','Latitude','Longitude']
    for feature in arc_records(EVANSTON, "Title in ('Dead Rodent-Rat','Rodents- Rats')",fields):
        r=feature['attributes']
        kind = 'Dead rat report' if r['Title']=='Dead Rodent-Rat' else 'Rat complaint'
        yield [r['ID'],arc_day(r['Date_Created'],'America/Chicago'),
               r['Latitude'],r['Longitude'],r['Title'],kind]


def config(name,state,center,source,url,notes,fetch):
    return dict(name=name,state=state,center=center,source=source,url=url,notes=notes,fetch=fetch)


CITIES = {
 'new-york':config('New York','NY',[40.71,-73.98],'NYC Open Data · 311 service requests',NY+'/d/erm2-nwe9',
    'Combines the 2010–2019 archive (76ig-c548) and 2020 onward (erm2-nwe9). Source category Rodent, excluding mouse-only sightings. Rat Sighting is a separate filter. Other descriptors include conditions that attract rodents.',new_york),
 'chicago':config('Chicago','IL',[41.88,-87.63],'Chicago Data Portal · 311 and historical rodent baiting',CHI+'/d/v6vf-nfxy',
    'The historical baiting archive (97t6-zrhs) and nonlegacy 311 cases (v6vf-nfxy) use different request numbers. Excludes records the city marked duplicate. There is a gap between feeds around the 2018–19 changeover. Baiting requests describe a service.',chicago),
 'san-francisco':config('San Francisco','CA',[37.77,-122.42],'DataSF · 311 Cases',SF,
    'The city combines rodent and insect infestations in one building complaint subtype. Every record here is labeled mixed. Selecting rat sightings excludes these cases.',san_francisco),
 'washington-dc':config('Washington','DC',[38.90,-77.02],'Open Data DC · Annual 311 City Service Requests',DC,
    'Annual layers only, with rodent in the municipal service description. The 90-day and fiscal-year views repeat annual cases and are excluded. Includes inspection, treatment and vector-control requests.',washington),
 'detroit':config('Detroit','MI',[42.33,-83.05],'City of Detroit · Improve Detroit issues',DET,
    'Municipal Improve Detroit requests labeled Rodent Extermination. Service requests may cover rodents other than rats.',detroit),
 'hartford':config('Hartford','CT',[41.76,-72.68],'City of Hartford · Service Requests',HART,
    'Annual layers of externally reported rodent complaints. Uses the city record number across layers and the published opened date. Geometry comes directly from the city layer.',hartford),
 'somerville':config('Somerville','MA',[42.39,-71.10],'City of Somerville · 311 Service, Information, and Feedback Requests',SOM,
    'Includes Rats, assistance program requests and school rodent control. General program inquiries are excluded. No point coordinates are published. Included in totals and CSV.',somerville),
 'evanston':config('Evanston','IL',[42.046,-87.687],'City of Evanston · 311 Service Requests (2013 to 2022)',EVANSTON,
    'Historical city archive. Separates the original Dead Rodent-Rat and Rodents- Rats request types. The archive stops in 2022 and cannot support a present-day trend.',evanston),
 'norfolk':config('Norfolk','VA',[36.85,-76.29],'City of Norfolk · MyNorfolk service requests',NOR,
    'Rat Observed and Potential Rat Harborage have separate labels. Source provides address text without coordinates. Reports are included in totals and CSV without invented map points.',norfolk),
}
