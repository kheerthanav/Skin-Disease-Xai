import math, requests

OVERPASS_URL = 'https://overpass-api.de/api/interpreter'

QUERY = """
[out:json][timeout:20];
(
  node[amenity=hospital](around:{radius},{lat},{lon});
  way[amenity=hospital](around:{radius},{lat},{lon});
  relation[amenity=hospital](around:{radius},{lat},{lon});
  node[amenity=clinic](around:{radius},{lat},{lon});
  way[amenity=clinic](around:{radius},{lat},{lon});
  relation[amenity=clinic](around:{radius},{lat},{lon});
  node[healthcare=clinic](around:{radius},{lat},{lon});
  way[healthcare=clinic](around:{radius},{lat},{lon});
  relation[healthcare=clinic](around:{radius},{lat},{lon});
  node[amenity=pharmacy](around:{radius},{lat},{lon});
  way[amenity=pharmacy](around:{radius},{lat},{lon});
  relation[amenity=pharmacy](around:{radius},{lat},{lon});
);
out center tags;
"""

def haversine(lat1, lon1, lat2, lon2):
    r=6371.0088
    p1,p2=math.radians(lat1),math.radians(lat2)
    dphi=math.radians(lat2-lat1); dl=math.radians(lon2-lon1)
    a=math.sin(dphi/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*r*math.asin(math.sqrt(a))

def search(lat, lon, radius=5000):
    radius=max(500,min(int(radius),15000))
    q=QUERY.format(lat=lat,lon=lon,radius=radius)
    response=requests.post(OVERPASS_URL,data=q,timeout=30,headers={'User-Agent':'DermaXAI-starter/1.0'})
    response.raise_for_status()
    elements=response.json().get('elements',[])
    results=[]; seen=set()
    for e in elements:
        tags=e.get('tags',{})
        center=e.get('center',{})
        elat=e.get('lat',center.get('lat')); elon=e.get('lon',center.get('lon'))
        if elat is None or elon is None: continue
        name=tags.get('name') or tags.get('official_name') or 'Unnamed healthcare facility'
        key=(name,round(float(elat),5),round(float(elon),5))
        if key in seen: continue
        seen.add(key)
        amenity=tags.get('amenity') or tags.get('healthcare') or 'healthcare'
        typ='Hospital' if amenity=='hospital' else 'Pharmacy' if amenity=='pharmacy' else 'Clinic / healthcare facility'
        if any('dermat' in str(v).lower() or 'skin' in str(v).lower() for v in tags.values()): typ='Dermatology / skin clinic'
        km=haversine(float(lat),float(lon),float(elat),float(elon))
        results.append({'name':name,'type':typ,'distance_km':round(km,2),'lat':elat,'lon':elon,
                        'map_url':f'https://www.openstreetmap.org/?mlat={elat}&mlon={elon}#map=18/{elat}/{elon}'})
    results.sort(key=lambda x:x['distance_km'])
    return results[:30]
