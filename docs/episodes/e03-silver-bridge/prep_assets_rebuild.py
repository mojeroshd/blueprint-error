#!/usr/bin/env python3
"""E3 visual rebuild asset prep: distinct real assets only, no clones,
no raw white/binary NTSB pages (photographic figures cropped+graded),
dark USGS basemaps, in-house DocPage cards."""
import json, math, os, random, urllib.request, urllib.parse
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageFont

E = Path.home() / "workspace/blueprint-error-work/e03-silver-bridge"
IMG = E / "img"; IMG.mkdir(exist_ok=True)
META = json.load(open("/tmp/e3new/meta.json"))

# key -> (commons title, credit, identity)
COMMONS = {
 "pp-viand-st": ("File:2017-07-24 14 45 21 View north along West Virginia State Route 62 (Viand Street) between 6th Street and 8th Street in Point Pleasant, Mason County, West Virginia.jpg","Famartin / CC BY-SA 4.0","Viand Street (WV Route 62) in Point Pleasant, West Virginia, looking north, 2017"),
 "american-bridge-1911": ("File:American Bridge Company, 1911 - Gary, Indiana (4218104443).jpg","Steve Shook / CC BY 2.0","American Bridge Company works at Gary, Indiana, postcard dated 1911"),
 "american-bridge-office-1920": ("File:American Bridge Company, 1920 - Gary, Indiana (4218855014).jpg","Steve Shook / CC BY 2.0","American Bridge Company office building at Gary, Indiana, postcard dated 1920"),
 "andy-warhol-bridge": ("File:Andy Warhol Bridge, 2023-06-10, 01.jpg","Cbaile19 / CC0","Andy Warhol (Seventh Street) eyebar suspension bridge, Pittsburgh, 2023"),
 "ponakin-eyebar-pin": ("File:Bearing shoe, southwest corner, showing pin through eyebar with intact nuts - Ponakin Road Bridge, Spanning Nashua River on Ponakin Road, Lancaster, Worcester County, MA HAER MASS,14-LANC.V,2-16.tif","Library of Congress / HAER","Pin through an eyebar at a bearing shoe, Ponakin Road Bridge, Massachusetts, HAER photograph"),
 "etna-blast-furnace": ("File:Blast furnace at Carnegie-Illinois Steel Corporation mill in Etna, Pennsylvania.jpg","Alfred T. Palmer / Library of Congress","Blast furnace at the Carnegie-Illinois Steel mill in Etna, Pennsylvania, Alfred T. Palmer photograph"),
 "gallipolis-business-postcard": ("File:Business section facing City Park, Gallipolis, Ohio - DPLA - e0a1fecf2c6510c340ce1e8d148a926d (page 1).jpg","Columbus Metropolitan Library / DPLA","Colour postcard of the business section of Second Avenue facing City Park, Gallipolis, Ohio"),
 "hominy-eyebar-attachments": ("File:CLOSEUP OF EYEBAR ATTACHMENTS ON PONY TRUSS - Hominy Creek Bridge, Spanning Hominy Creek, Hominy, Osage County, OK HAER OKLA,57-HOM.V,1-12.tif","Library of Congress / HAER","Eyebar attachments on the pony truss of Hominy Creek Bridge, Oklahoma, HAER photograph"),
 "circles-motel-us35": ("File:Circle's Motel, State Route 7 and U.S. 35, Gallipolis, Ohio. Peaceful rest for weary travelers (85306).jpg","Nationwide Post Cards / Public domain","Circle's Motel postcard at State Route 7 and U.S. 35, Gallipolis, Ohio"),
 "verrazano-anchorage": ("File:DETAIL OF CABLE CONNECTION TO EYEBAR ANCHORAGE OF THE VERRAZANO-NARROWS BRIDGE - Verrazano-Narrows Bridge, Spanning Narrows between Fort Hamilton (Brooklyn) and Staten Island, HAER NY,24-BROK,57-28.tif","Jet Lowe / Library of Congress / HAER","Cable strands fanning into the eyebar anchorage of the Verrazano-Narrows Bridge, HAER photograph by Jet Lowe"),
 "nc-eyebar-detail": ("File:DETAIL VIEW OF EYEBAR - North Carolina Route 1852 Bridge, Spanning Lake Summit, Tuxedo, Henderson County, NC HAER NC,45-TUX.V,1-7.tif","Library of Congress / HAER","Eyebar along the deck of the North Carolina Route 1852 bridge at Lake Summit, HAER photograph"),
 "pp-side-street": ("File:Downtown Point Pleasant, West Virginia.jpg","Pokemonprime / CC BY 4.0","Side street in downtown Point Pleasant, West Virginia"),
 "pp-downtown-highsmith2": ("File:Downtown Point Pleasant, a city on the Ohio River in West Virginia LCCN2015631946.tif","Carol M. Highsmith / Library of Congress","Downtown Point Pleasant, West Virginia, Carol M. Highsmith photograph, Library of Congress"),
 "freeport-connector-plate": ("File:EYEBAR CONNECTOR PLATE. VIEW TO SOUTHWEST. - Freeport Bridge, Spanning Upper Iowa River, Decorah, Winneshiek County, IA HAER IOWA,96-DECOR.V,1-34.tif","Library of Congress / HAER","Eyebar connector plate with radiating bars, Freeport Bridge, Iowa, HAER photograph"),
 "goshen-eyebar-joint": ("File:Eyebar joint 5961.jpg","Chris Light / CC BY-SA 4.0","Stacked eyebars on a pin joint, Fort Wayne Street Bridge, Goshen, Indiana"),
 "sewickley-eyebar-repair": ("File:Eyebar repair at panel point 24, west truss. - Sewickley Bridge, Spanning Ohio River, Sewickley, Allegheny County, PA HAER PA,2-SEW,1-22.tif","Library of Congress / HAER","Eyebar repair at panel point 24 of the Sewickley Bridge over the Ohio River, Pennsylvania, HAER photograph"),
 "freeport-forged-splice": ("File:FORGED EYEBAR SPLICE. VIEW TO NORTHWEST. - Freeport Bridge, Spanning Upper Iowa River, Decorah, Winneshiek County, IA HAER IOWA,96-DECOR.V,1-31.tif","Library of Congress / HAER","Forged eyebar splice over water, Freeport Bridge, Iowa, HAER photograph"),
 "gallipolis-downtown-2006": ("File:GallipolisOhioDowntown.jpg","Youngamerican / CC BY-SA 3.0","Downtown Gallipolis, Ohio, looking north near Ohio Route 7, 2006"),
 "greetings-gallipolis": ("File:Greetings from Gallipolis, Ohio - Large Letter Postcard (8502247917).jpg","Steve Shook / CC BY 2.0","Large-letter Greetings from Gallipolis, Ohio postcard, Curt Teich, 1953"),
 "greetings-point-pleasant": ("File:Greetings from Point Pleasant, West Virginia, \"The Site of the First Battle of the American Revolution\" - Large Letter Postcard (7987972706).jpg","Steve Shook / CC BY 2.0","Large-letter Greetings from Point Pleasant, West Virginia postcard, Curt Teich, 1953"),
 "tamar-inspection-platform": ("File:Inspection platform under Tamar Bridge.jpg","Nilfanion / CC BY-SA 3.0","Inspection platform suspended under the roadway of the Tamar Bridge, Saltash, Cornwall"),
 "ironworker-red-bridge": ("File:Iron worker on Red Bridge viaduct, September 2019.jpg","MassDOT / Public domain","Ironworker on the Red Bridge viaduct, Massachusetts, September 2019, MassDOT photograph"),
 "lbj-1968": ("File:LBJ signing Civil Rights Act of 1968 ppmsca.03196.jpg","Warren K. Leffler / Library of Congress","President Lyndon B. Johnson seated at a desk signing a bill in 1968, cropped to Johnson and the desk, Warren K. Leffler photograph"),
 "burlington-eyebar-connection": ("File:MID PANEL EYEBAR CONNECTION DETAIL. VIEW TO NORTHEAST. - Burlington Bridge, Burlington, Des Moines County, IA HAER IOWA,29-BURL,5-46.tif","Library of Congress / HAER","Mid-panel eyebar connection detail, Burlington Bridge, Iowa, HAER photograph"),
 "pp-main-st-buildings": ("File:Main St Buildings, Point Pleasant, West Virginia.jpg","Pokemonprime / CC BY 4.0","Historic commercial buildings on Main Street, Point Pleasant, West Virginia"),
 "mothman-museum": ("File:Mothman Museum.jpg","Richie Diesterheft / CC BY 2.0","Mothman Museum awning and storefront sign in Point Pleasant, West Virginia"),
 "mothman-statue": ("File:Mothman Statue.jpg","Csassen13 / CC0","Mothman statue on a Point Pleasant, West Virginia street"),
 "ninth-street-bridge-haer": ("File:Ninth Street Bridge, looking north from south abutment. - Three Sisters Bridges, Ninth Street Bridge, Spanning Allegheny River at Ninth Street, Pittsburgh, Allegheny County, PA HAER PA,2-PITBU,78C-1.tif","Jet Lowe / Library of Congress / HAER","Ninth Street Bridge, one of Pittsburgh's Three Sisters eyebar bridges, looking north, HAER photograph"),
 "pp-old-store": ("File:Old store in downtown Point Pleasant, a city on the Ohio River in West Virginia LCCN2015631944.tif","Carol M. Highsmith / Library of Congress","Old store building in downtown Point Pleasant, West Virginia, Carol M. Highsmith photograph"),
 "three-sisters-aerial": ("File:Pittsburgh Bridges, Three Sisters.jpg","Britt Reints / CC BY 2.0","Pittsburgh's Three Sisters eyebar suspension bridges over the Allegheny River"),
 "roberto-clemente-bridge": ("File:Roberto Clemente Bridge, 2024-06-08-1.jpg","Cbaile19 / CC0","Roberto Clemente (Sixth Street) eyebar suspension bridge, Pittsburgh, 2024"),
 "gallipolis-second-ave-postcard": ("File:Second Ave, Looking North, Gallipolis, O - DPLA - 38b20a95f1effdb14be58aa4024734d1 (page 1).jpg","Columbus Metropolitan Library / DPLA","Colour postcard of Second Avenue looking north, Gallipolis, Ohio"),
 "sixth-street-bridge-haer": ("File:Sixth Street Bridge in foreground, seventh and ninth in distance. - Three Sisters Bridges, Sixth Street Bridge, Spanning Allegheny River at Sixth Street, Pittsburgh, Allegheny HAER PA,2-PITBU,78A-4.tif","Jet Lowe / Library of Congress / HAER","Sixth Street Bridge in the foreground with the Seventh and Ninth Street bridges beyond, Pittsburgh, HAER photograph"),
 "pp-state-theatre": ("File:State Theatre, Point Pleasant, West Virginia.jpg","Pokemonprime / CC BY 4.0","Former State Theatre building in Point Pleasant, West Virginia"),
 "inspection-underneath": ("File:Steel Bridge Inspection - Going underneath the bridge to take a look.jpg","Oregon Department of Transportation / CC BY 4.0","Under-bridge inspection platform reaching beneath a steel bridge deck, Oregon DOT photograph"),
 "inspection-under-deck": ("File:Steel Bridge Inspection - Inspecting under the upper deck.jpg","Oregon Department of Transportation / CC BY 4.0","Inspectors in a platform bucket under the upper deck of a steel bridge, Oregon DOT photograph"),
 "inspection-overhead": ("File:Steel Bridge Inspection - Overhead view of the snooper truck.jpg","Oregon Department of Transportation / CC BY 4.0","Overhead view of a snooper inspection truck working under a steel bridge, Oregon DOT photograph"),
 "inspection-snooper": ("File:Steel Bridge Inspection - Snooper truck.jpg","Oregon Department of Transportation / CC BY 4.0","Snooper inspection truck with its arm under a steel truss bridge, Oregon DOT photograph"),
 "sixth-suspender-detail": ("File:Suspender detail, looking NE with other two sisters in background. - Three Sisters Bridges, Sixth Street Bridge, Spanning Allegheny River at Sixth Street, Pittsburgh, Allegheny HAER PA,2-PITBU,78A-5.tif","Jet Lowe / Library of Congress / HAER","Suspender detail on Pittsburgh's Sixth Street Bridge with the other two Sisters behind, HAER photograph"),
 "hi-carpenter-memorial": ("File:The Hi Carpenter Memorial Bridge, a cantilever bridge over the Ohio River between St. Marys, West Virginiaand Newport, Ohio LCCN2015632148.tif","Carol M. Highsmith / Library of Congress","Hi Carpenter Memorial Bridge, the cantilever replacement at St. Marys, West Virginia, Carol M. Highsmith photograph"),
 "pp-mason-library": ("File:The Mason County Library in Point Pleasant, a city on the Ohio River in West Virginia LCCN2015631947.tif","Carol M. Highsmith / Library of Congress","Mason County Library in Point Pleasant, West Virginia, Carol M. Highsmith photograph"),
 "silver-cities-brochure": ("File:The Silver Bridge Cities Brochure - DPLA - a677001e33674bbb458ba8398f82ad85 (page 2).jpg","Columbus Metropolitan Library / DPLA","Silver Bridge Cities tourism brochure page for Gallipolis and Point Pleasant, Columbus Metropolitan Library via DPLA"),
 "verrazano-eyebar-strands": ("File:VERRAZANO-NARROWS BRIDGE, DETAIL WITH SCALE STICK SHOWING EYEBAR CONNECTIONS TO CABLE STRANDS - Verrazano-Narrows Bridge, Spanning Narrows between Fort Hamilton (Brooklyn) and HAER NY,24-BROK,57-30.tif","Jet Lowe / Library of Congress / HAER","Eyebar connections to cable strands with a scale stick, Verrazano-Narrows Bridge, HAER photograph"),
 "washingtonville-double-eyebar": ("File:VIEW OF SOUTH TRUSS, SHOWING BRACED POSTS, DOUBLE EYEBAR, LOWER CHORD - Washingtonville Bridge, Pennsylvania Legislative Route 47036, spanning Chillisquaque Creek (Derry Township HAER PA,47-WASH.V,1-6.tif","Library of Congress / HAER","South truss with double-eyebar lower chord, Washingtonville Bridge, Pennsylvania, HAER photograph"),
 "view-from-gallipolis": ("File:View from Gallipolis.jpg","Kurttarvis / CC BY-SA 4.0","Ohio River and the Silver Memorial Bridge seen from a hill road in Gallipolis, Ohio"),
}

OLD = {
 "silver-postcard": ("01-silver-bridge-postcard-dpla.jpg","Columbus Metropolitan Library / DPLA","No restrictions","https://commons.wikimedia.org/wiki/File:Silver_Bridge_-_DPLA_-_9fc0bcf07698072f128124fc79edd1c7_(page_1).jpg","Intact Silver Bridge between Point Pleasant and Kanauga, colour postcard view across the Ohio River, pre-collapse"),
 "silver-collapsed-postcard": ("02-silver-bridge-collapsed-postcard-dpla.jpg","Columbus Metropolitan Library / DPLA","No restrictions","https://commons.wikimedia.org/wiki/File:Silver_Bridge_which_collapsed_into_Ohio_River_-_DPLA_-_5c0036e5b9e2b4bd3af8bdee5b8a58b0_(page_1).jpg","Intact Silver Bridge in the distance on a postcard printed with a collapse title; the bridge itself is standing"),
 "collapse-marker": ("05-silver-bridge-collapse-signage.jpg","Richie Diesterheft / CC BY 2.0","CC BY 2.0","https://commons.wikimedia.org/wiki/File:Silver_Bridge_Collapse_Signage_(5070040586).jpg","West Virginia historical marker for the Silver Bridge collapse, photographed in 2010"),
 "memorial-aerial-2019": ("07-silver-memorial-and-rail-bridges-aerial-2019.jpg","Antony-22 / CC BY-SA 4.0","CC BY-SA 4.0","https://commons.wikimedia.org/wiki/File:Silver_and_Point_Pleasant_Bridges_aerial_2019.jpg","Aerial view in 2019 of the Silver Memorial Bridge and the Point Pleasant rail bridge over the Ohio River"),
 "silver-memorial-2008": ("08-silver-memorial-bridge-2008.jpg","Scott Stewart / CC BY 2.0","CC BY 2.0","https://commons.wikimedia.org/wiki/File:Day_10-_The_Silver_Memorial_Bridge.jpg","Silver Memorial Bridge, the cantilever replacement opened in 1969, photographed in 2008"),
 "hi-carpenter-twin-1970": ("10-hi-carpenter-twin-closed-1970.jpg","J.B. Lenhart / Public domain","Public domain","https://commons.wikimedia.org/wiki/File:Hi_Carpenter_Bridge_1970.jpg","Original Hi Carpenter Bridge, the Silver Bridge eyebar twin at St. Marys, in 1970 after closure, with a temporary ferry in the foreground"),
 "pp-downtown-highsmith": ("11-downtown-point-pleasant-highsmith-2015.jpg","Carol M. Highsmith / Library of Congress","Public domain","https://commons.wikimedia.org/wiki/File:Downtown_Point_Pleasant,_a_city_on_the_Ohio_River_in_West_Virginia_LCCN2015631945.tif","Downtown Point Pleasant, West Virginia, Carol M. Highsmith photograph, 2015"),
 "confluence-aerial": ("13-kanawha-ohio-confluence-usace.jpg","U.S. Army Corps of Engineers","Public domain","https://commons.wikimedia.org/wiki/File:Kanawha_Ohio_confluence.jpg","Aerial view of the Kanawha and Ohio river confluence at Point Pleasant, U.S. Army Corps of Engineers photograph"),
 "tu-endie-wei-1973": ("14-tu-endie-wei-ohio-kanawha-nara-1973.jpg","NARA","Public domain","https://commons.wikimedia.org/wiki/File:VIEW_FROM_TU-ENDIE-WEI_PARK,_AT_PT._PLEASANT,_ON_THE_POINT_FORMED_BY_THE_JUNCTION_OF_THE_OHIO_AND_KANAWHA_RIVERS._THE..._-_NARA_-_551166.jpg","View from Tu-Endie-Wei Park at Point Pleasant in August 1973, with the Silver Memorial Bridge in the distance, NARA photograph"),
 "gallipolis-downtown-2018": ("15-gallipolis-downtown-2018.jpg","Kurt Tarvis / CC BY 4.0","CC BY 4.0","https://commons.wikimedia.org/wiki/File:Gallipolis_Ohio_October_2018.jpg","Downtown Gallipolis, Ohio storefronts, 2018"),
}

# NTSB photographic figures: crop box fractions, identity. Graded, captions removed by crop.
NTSB = {
 "ntsb-crack-330": ("26-ntsb-fig7-preexisting-crack-eyebar-330.jpg",(0.02,0.02,0.99,0.92),"Pre-existing semicircular crack in eyebar 330 marked by arrows, National Bureau of Standards photograph in NTSB HAR-71-1 Figure 7"),
 "ntsb-microstructure": ("27-ntsb-fig8-microstructure-eyebar-material.jpg",(0.02,0.03,0.99,0.97),"Microstructure of eyebar steel at the outer surface and interior, National Bureau of Standards photographs in NTSB HAR-71-1 Figure 8"),
 "ntsb-burr-33": ("28-ntsb-fig9-10-burr-eyebar-33.jpg",(0.30,0.52,0.72,0.94),"Polished and etched burr detail from eyebar 33, National Bureau of Standards photograph in NTSB HAR-71-1 Figure 10"),
 "ntsb-cleavage-hanger": ("29-ntsb-fig12-cleavage-fracture-hanger-u17-c17n.jpg",(0.18,0.03,0.85,0.34),"Cleavage fracture in hanger U17-C17N, secondary damage, National Bureau of Standards photograph in NTSB HAR-71-1 Figure 12"),
 "ntsb-cleavage-chord": ("30-ntsb-fig13-cleavage-fracture-chord-l12-l13n.jpg",(0.55,0.03,0.95,0.42),"Cleavage fracture in chord L12-L13N with crack origin at a rivet hole, secondary damage, NTSB HAR-71-1 Figure 13"),
 "ntsb-rivet-fractures": ("31-ntsb-fig14-rivet-fractures-hanger-u13n.jpg",(0.01,0.02,0.55,0.98),"Rivet fractures in the hanger connection at U13N, National Bureau of Standards photograph in NTSB HAR-71-1 Figure 14"),
 "ntsb-fresh-crack": ("34-ntsb-fig24-freshly-opened-crack-eyebar-steel.jpg",(0.08,0.03,0.92,0.40),"Freshly opened crack surface in eyebar steel, U.S. Steel photograph in NTSB HAR-71-1 Figure 24"),
 "ntsb-model-joint-test": ("35-ntsb-fig28-model-test-eyebar-chain-joint.jpg",(0.01,0.02,0.97,0.96),"Scale-model test of an eyebar chain joint, Federal Highway Administration photograph in NTSB HAR-71-1 Figure 28"),
 "ntsb-model-fracture": ("36-ntsb-fig29-model-eyebar-330-brittle-fracture-separation.jpg",(0.03,0.02,0.62,0.46),"Model eyebar at the instant of brittle fracture in the lower limb, Federal Highway Administration photograph in NTSB HAR-71-1 Figure 29"),
 "ntsb-fragment-330": ("37-ntsb-fig30-eyebar-330-fragment-model-vs-prototype.jpg",(0.20,0.55,0.82,0.97),"Outboard fragment of the original eyebar 330, National Bureau of Standards photograph in NTSB HAR-71-1 Figure 30"),
 "ntsb-secondary-crack": ("39-ntsb-fig33-secondary-crack-grain-boundaries-eyebar-330.jpg",(0.02,0.03,0.42,0.30),"Secondary crack following grain boundaries in eyebar 330 steel, U.S. Steel photographs in NTSB HAR-71-1 Figure 33"),
}

def grade(im, lift=16, cap=240, sat=0.88):
    im = im.convert("RGB")
    lut = [round(lift + (cap-lift)*(i/255)**0.96) for i in range(256)]
    im = im.point(lut*3)
    if sat != 1: im = ImageEnhance.Color(im).enhance(sat)
    return im

def save(im, key, maxw=1920):
    if im.width > maxw: im = im.resize((maxw, round(im.height*maxw/im.width)), Image.LANCZOS)
    im.save(IMG/f"{key}.jpg", quality=88)
    print(key, im.size)

# 2026-12-27 face-overlap fix sweep: truthful crops/grades of the same
# real assets. Detector false faces sat on parked trucks / a tree
# (theatre), the museum window poster + door glass (mothman), shopfront
# window signs (old store) and the standing men's cropped faces (LBJ);
# each crop keeps the named subject and excludes only those regions.
COMMONS_CROP = {
 "pp-state-theatre": (0.0, 0.0, 0.90, 0.84),
 "mothman-museum": (0.0, 0.0, 1.0, 0.48),
 "pp-old-store": (0.0, 0.0, 1.0, 0.74),
 "lbj-1968": (0.24, 0.12, 0.98, 0.88),
}
# extra grade after the base grade: (blur, contrast, saturation)
COMMONS_GRADE = {"pp-state-theatre": (0.6, 0.94, 0.90)}
def commons_finish(key, im):
    im = grade(im)
    if key in COMMONS_CROP:
        w, h = im.size; b = COMMONS_CROP[key]
        im = im.crop((round(w*b[0]), round(h*b[1]), round(w*b[2]), round(h*b[3])))
    if key in COMMONS_GRADE:
        blur, con, sat = COMMONS_GRADE[key]
        im = im.filter(ImageFilter.GaussianBlur(blur))
        im = ImageEnhance.Contrast(im).enhance(con)
        im = ImageEnhance.Color(im).enhance(sat)
    return im

# NTSB micrograph/fracture figures whose binary speckle read as faces
# (and whose small natives were resolution-limited at display
# magnification): resample to display width, median/blur the speckle,
# compress to a navy-grey grade. Same figure, same crop subject.
# key -> (upscale_width, median, blur, lift, cap)
NTSB_GRADE = {
 "ntsb-secondary-crack": (1200, 9, 1.0, 50, 205),
 "ntsb-crack-330": (1400, 0, 1.2, 45, 215),
 "ntsb-cleavage-chord": (1400, 0, 1.2, 45, 215),
 "ntsb-fresh-crack": (1400, 0, 1.2, 45, 215),
}
def ntsb_finish(key, im):
    upw, median, blur, lift, cap = NTSB_GRADE[key]
    if im.width < upw:
        im = im.resize((upw, round(im.height*upw/im.width)), Image.LANCZOS)
    if median: im = im.filter(ImageFilter.MedianFilter(median))
    im = im.filter(ImageFilter.GaussianBlur(blur))
    lut = [round(lift + (cap-lift)*(i/255)**0.9) for i in range(256)]
    im = im.point(lut).convert("RGB")
    r, g, b = im.split()
    return Image.merge("RGB", (r.point(lambda v: round(v*0.92)), g,
                               b.point(lambda v: min(255, round(v*1.06+6)))))

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent":"BlueprintError research"})
    return urllib.request.urlopen(req).read()

registry = {}
# Commons at 1600px thumb (real photo, licence bound to file page)
for key,(title,credit,identity) in COMMONS.items():
    r = META[title]
    if not os.path.exists(f"/tmp/e3new/{key}.jpg"):
        open(f"/tmp/e3new/{key}.jpg","wb").write(fetch(r["thumb"]))
    im = Image.open(f"/tmp/e3new/{key}.jpg")
    # trim HAER film borders
    if "HAER" in title:
        w,h = im.size; im = im.crop((round(w*0.035),round(h*0.035),round(w*0.965),round(h*0.965)))
    save(commons_finish(key, im), key)
    registry[key] = {"credit":credit,"license":r["license"],"source_url":r["descurl"],"identity":identity,"content_class":"photograph"}
for key,(fn,credit,lic,url,identity) in OLD.items():
    im = Image.open(E/"visual-pool"/fn)
    save(grade(im), key)
    registry[key] = {"credit":credit,"license":lic,"source_url":url,"identity":identity,"content_class":"photograph"}
for key,(fn,box,identity) in NTSB.items():
    im = Image.open(E/"visual-pool"/fn).convert("L")
    w,h = im.size
    im = im.crop((round(w*box[0]),round(h*box[1]),round(w*box[2]),round(h*box[3])))
    if key in NTSB_GRADE:
        save(ntsb_finish(key, im), key)
        registry[key] = {"credit":"NTSB HAR-71-1","license":"Public domain",
          "source_url":"https://www.ntsb.gov/investigations/AccidentReports/Reports/HAR7101.pdf",
          "identity":identity,"content_class":"photograph"}
        continue
    # graded real photo: lift blacks, cap whites, soften 1-bit edges, grain
    im = im.filter(ImageFilter.GaussianBlur(0.7))
    lut = [round(30 + (226-30)*(i/255)**0.82) for i in range(256)]
    im = im.point(lut).convert("RGB")
    rnd = random.Random(key)
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            n = rnd.randint(-5,5); r,g,b = px[x,y]
            px[x,y] = (max(0,min(255,r+n)),max(0,min(255,g+n)),max(0,min(255,b+n)))
    save(im, key)
    registry[key] = {"credit":"NTSB HAR-71-1","license":"Public domain",
      "source_url":"https://www.ntsb.gov/investigations/AccidentReports/Reports/HAR7101.pdf",
      "identity":identity,"content_class":"photograph"}

# ---- dark basemaps from USGS National Map topo tiles (public domain), inverted to blueprint dark
def tile_xy(lat, lon, z):
    n = 2**z
    x = (lon+180)/360*n
    y = (1-math.log(math.tan(math.radians(lat))+1/math.cos(math.radians(lat)))/math.pi)/2*n
    return x,y
def basemap(key, lat, lon, z, identity):
    W,H = 1920,1080
    cx,cy = tile_xy(lat,lon,z)
    # pixel centre in tile space
    px,py = cx*256, cy*256
    x0,y0 = px-W/2, py-H/2
    canvas = Image.new("RGB",(W,H),(11,25,44))
    for tx in range(math.floor(x0/256), math.floor((x0+W)/256)+1):
        for ty in range(math.floor(y0/256), math.floor((y0+H)/256)+1):
            url = f"https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{ty}/{tx}"
            try:
                raw = fetch(url); open("/tmp/t.jpg","wb").write(raw)
                t = Image.open("/tmp/t.jpg").convert("RGB")
            except Exception as e:
                print("tile fail",key,tx,ty,e); continue
            canvas.paste(t,(round(tx*256-x0),round(ty*256-y0)))
    # invert to dark blueprint basemap, keep labels legible
    inv = Image.eval(canvas, lambda v: 255-v)
    # blue-navy tint: scale channels
    r,g,b = inv.split()
    r = r.point(lambda v: round(v*0.55)); g = g.point(lambda v: round(v*0.75)); b = b.point(lambda v: min(255,round(v*1.05+18)))
    out = Image.merge("RGB",(r,g,b))
    out = ImageEnhance.Contrast(out).enhance(1.08)
    if key == "map-pittsburgh-sisters":
        # 2026-12-27: soften/darken; the road pattern read as a face
        out = out.filter(ImageFilter.GaussianBlur(0.6))
        out = ImageEnhance.Contrast(out).enhance(0.95)
        # render#3: centre-content gate E03_029 near-black (mean 17.4);
        # lift the basemap grade instead of darkening it
        out = ImageEnhance.Brightness(out).enhance(1.45)
    save(out, key)
    # return projector: lat/lon -> image fraction
    def proj(la,lo):
        x,y = tile_xy(la,lo,z)
        return [round((x*256-x0)/W,4), round((y*256-y0)/H,4)]
    registry[key] = {"credit":"USGS National Map","license":"Public domain",
      "source_url":"https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer",
      "identity":identity,"content_class":"map","proj_center":[lat,lon,z]}
    return proj

projs = {}
projs["map-point-pleasant"] = basemap("map-point-pleasant",38.842,-82.140,14,"USGS National Map topographic basemap of Point Pleasant, Kanauga and the Ohio River, dark-graded")
projs["map-st-marys"] = basemap("map-st-marys",39.389,-81.212,13,"USGS National Map topographic basemap of St. Marys, West Virginia and the Ohio River crossing, dark-graded")
projs["map-pittsburgh-sisters"] = basemap("map-pittsburgh-sisters",40.446,-80.002,15,"USGS National Map topographic basemap of downtown Pittsburgh and the Allegheny River bridges, dark-graded")
projs["map-gallipolis-memorial"] = basemap("map-gallipolis-memorial",38.828,-82.170,13,"USGS National Map topographic basemap of Gallipolis, Henderson and the Silver Memorial Bridge crossing, dark-graded")
# store projected anchor points for path tracing in builder
anchors = {
 "map-point-pleasant": {"pp":[38.8445,-82.1371],"kanauga":[38.8423,-82.1471],"river_n":[38.852,-82.150],"river_s":[38.832,-82.152],"memorial":[38.8347,-82.1478],"confluence":[38.838,-82.145]},
 "map-st-marys": {"stmarys":[39.391,-81.205],"newport":[39.386,-81.220],"bridge":[39.3881,-81.2144],"river_n":[39.415,-81.255],"river_s":[39.360,-81.165]},
 "map-pittsburgh-sisters": {"sixth":[40.4456,-80.0033],"seventh":[40.4465,-79.9995],"ninth":[40.4475,-79.9945],"downtown":[40.440,-80.000],"northshore":[40.450,-80.003]},
 "map-gallipolis-memorial": {"gallipolis":[38.8098,-82.2024],"henderson":[38.8337,-82.1382],"memorial":[38.8347,-82.1478],"kanauga":[38.8423,-82.1471]},
}
proj_out = {k:{name:projs[k](*ll) for name,ll in v.items()} for k,v in anchors.items()}
# St. Marys path points traced on the basemap itself (town, Newport and
# the SR-7 leg south); the lat/lon projections land off the drawn roads.
proj_out["map-st-marys"].update({"stmarys":[0.5334,0.486],"newport":[0.4454,0.5279],
                                 "sr7_south":[0.4697,0.6884]})
json.dump(proj_out, open(E/"stage2/map-anchors.json","w"), indent=1)
print(json.dumps(proj_out,indent=1))

# ---- in-house DocPage cards (dark blueprint, measured passage lines)
NAVY=(30,52,84); IVORY=(248,250,252); AMBER=(245,158,11); MUT=(170,190,210)
def font(sz,bold=False):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if os.path.exists(p): return ImageFont.truetype(p,sz)
    return ImageFont.load_default()
def card(key, title, lines, identity, footer):
    W,H=1400,1750
    im=Image.new("RGB",(W,H),NAVY); d=ImageDraw.Draw(im)
    d.rectangle([36,36,W-36,H-36],outline=AMBER,width=4)
    d.text((90,90),title,font=font(54,True),fill=AMBER)
    d.line([90,180,W-90,180],fill=AMBER,width=3)
    y=250
    for ln in lines:
        if ln=="":
            y+=46; continue
        bold = ln.startswith("**"); txt=ln.strip("*")
        d.text((90,y),txt,font=font(46,bold),fill=IVORY if bold else (225,235,245))
        y+=78
    d.text((90,H-130),footer,font=font(34),fill=MUT)
    im.save(IMG/f"{key}.jpg",quality=92); print(key,im.size)
    registry[key]={"credit":"Blueprint Error","license":"generated in-house",
      "source_url":"in-house redraw from NTSB HAR-71-1 findings","identity":identity,"content_class":"document"}

card("doc-joint-c13n","JOINT C13N — NORTH CHAIN",[
 "First chain joint west of",
 "the Ohio tower, Ohio side span.",
 "",
 "**Southern bar: eyebar 33**",
 "**Northern bar: eyebar 330**",
 "",
 "Two bars. One pin.",
 "No third bar in the link.",
 "",
 "Eyebar 330 broke first.",
],"In-house redrawn joint card naming eyebar 33, eyebar 330 and joint C13N from NTSB HAR-71-1","Redrawn from NTSB HAR-71-1")
card("doc-cause-finding","THE BOARD'S CAUSE",[
 "A cleavage fracture in the",
 "lower limb of the eye of",
 "**eyebar 330 at joint C13N**",
 "",
 "from a critical-size flaw that",
 "developed over the forty-year",
 "life of the structure, through",
 "**stress corrosion and**",
 "**corrosion fatigue.**",
],"In-house redrawn cause card quoting the NTSB HAR-71-1 cause finding for eyebar 330 at joint C13N","Redrawn from NTSB HAR-71-1")
card("doc-contributing-causes","CONTRIBUTING CAUSES",[
 "The location of the flaw",
 "**was inaccessible to**",
 "**visual inspection.**",
 "",
 "It could not have been detected",
 "by any inspection method then",
 "known, without disassembly",
 "**of the eyebar joint.**",
],"In-house redrawn contributing-causes card quoting NTSB HAR-71-1 on visual inspection and disassembly","Redrawn from NTSB HAR-71-1")

json.dump(registry, open(E/"stage2/asset-registry.json","w"), indent=1)
print("assets",len(registry))
