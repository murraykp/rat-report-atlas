/* Link to the original municipal request when the publisher supports an ID lookup.
   Other sources link to the official catalog or multi-layer service in the manifest. */
const atlasSocrataSources = {
    'cincinnati': ['data.cincinnati-oh.gov','gcej-gmiw','sr_number'],
    'cambridge': ['data.cambridgema.gov','2z9k-mv9g','ticket_id'],
    'san-francisco': ['data.sfgov.org','vw6y-z8j6','service_request_id'],
    'norfolk': ['data.norfolk.gov','nbyu-xjez','service_request_number'],
    'somerville': ['data.somervillema.gov','4pyi-uqq6','id'],
  };
window.recordSourceUrl = function recordSourceUrl(city, row) {
  const [id, day, , , original] = row;
  let lookup = atlasSocrataSources[city.id];
  switch (city.id) {
    case 'new-york':
      lookup = ['data.cityofnewyork.us',day < '2020' ? '76ig-c548' : 'erm2-nwe9','unique_key'];
      break;
    case 'chicago':
      lookup = day < '2019'
        ? ['data.cityofchicago.org','97t6-zrhs','service_request_number']
        : ['data.cityofchicago.org','v6vf-nfxy','sr_number'];
      break;
    case 'buffalo':
      lookup = original === 'Rodents (Req_Serv)'
        ? ['data.buffalony.gov','whkc-e5vr','case_reference']
        : ['data.buffalony.gov','3tj7-3tdz','casenumber'];
      break;
    case 'new-orleans':
      lookup = original === 'Rodent Complaint'
        ? ['data.nola.gov','3iz8-nghx','ticket_id']
        : ['data.nola.gov','2jgv-pqrq','service_request'];
      break;
    case 'kansas-city':
      lookup = original === 'Rats'
        ? ['data.kcmo.org','d4px-6rwg','reported_issue']
        : ['data.kcmo.org','7at3-sxhp','case_id'];
      break;
  }
  if (lookup) {
    const [host, dataset, field] = lookup;
    return 'https://' + host + '/resource/' + dataset + '.json?' + new URLSearchParams({[field]: id});
  }
  if (city.id === 'pittsburgh') {
    const query = new URLSearchParams({resource_id:'5202679a-d243-402e-b82a-63189995a942',filters:JSON.stringify({unique_id:id})});
    return 'https://data.wprdc.org/api/3/action/datastore_search?' + query;
  }
  if (city.id === 'detroit' || city.id === 'evanston') {
    const field = city.id === 'detroit' ? 'issue_id' : 'ID';
    if (/^\d+$/.test(id)) {
      const query = new URLSearchParams({where:field+'='+id,outFields:'*',returnGeometry:'false',f:'pjson'});
      return city.url+'/query?'+query;
    }
  }
  return city.url;
};
