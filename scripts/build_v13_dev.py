#!/usr/bin/env python3
"""Fetch the two native-resolution face regions of each dev tablet via Yale IIIF.
Regions were selected visually from the first frozen plate, without gold.
No plate bytes are committed. Manifest records exact JPEG checksums and source regions.
"""
import argparse, io, json, sys, time
from pathlib import Path
import requests
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"harness"))
from common import load,save,sha
DATA=ROOT/"data"
OUT=DATA/"v1.3-dev"
CACHE=DATA/"cache"/"v13-dev"
def fetch(url):
    r=requests.get(url,timeout=90);r.raise_for_status();return r
def main():
    p=argparse.ArgumentParser();p.add_argument("--verify",action="store_true");args=p.parse_args()
    rows=[r for r in load(DATA/"prompts/main.json") if r["split"]=="dev"]
    regions=load(OUT/"face_regions.json");prov=load(DATA/"provenance/main.json")
    assert len(rows)==45 and set(regions)=={r["id"] for r in rows}
    old={r["id"]:r for r in load(OUT/"inputs.json")} if (OUT/"inputs.json").exists() else {}
    CACHE.mkdir(parents=True,exist_ok=True);manifest=[]
    for row in rows:
        rid=row["id"]; spec=regions[rid];source=prov[rid]["photos"][spec["source_index"]]
        base=source["url"].split("/full/")[0]
        if rid in old:
            width,height=old[rid]["source_size"]
        else:
            if args.verify:raise ValueError("Missing frozen source metadata")
            info=fetch(base+"/info.json").json();width,height=info["width"],info["height"]
        images=[]
        for face in ("obverse","reverse"):
            a,b,c,d=spec[face];x,y=round(a*width),round(b*height)
            w,h=round(c*width)-x,round(d*height)-y
            assert 0<=x<x+w<=width and 0<=y<y+h<=height
            # Full native pixels. Yale IIIF returns these regions as JPEG.
            # Tile only if the face exceeds a hard 8,000-pixel image dimension.
            nx=(w+7999)//8000;ny=(h+7999)//8000
            for iy in range(ny):
                for ix in range(nx):
                    left=x+ix*w//nx;right=x+(ix+1)*w//nx
                    top=y+iy*h//ny;bottom=y+(iy+1)*h//ny
                    rect=[left,top,right-left,bottom-top]
                    url=f"{base}/"+",".join(map(str,rect))+"/full/0/default.jpg"
                    file=f"{rid}-{face}-{iy+1}-{ix+1}.jpg";path=CACHE/file
                    if not path.exists():
                        if args.verify:raise ValueError("Missing downloaded input")
                        path.write_bytes(fetch(url).content);time.sleep(.2)
                    data=path.read_bytes(); im=Image.open(io.BytesIO(data))
                    assert list(im.size)==rect[2:] and im.format=="JPEG",(rid,face,im.size,rect)
                    images.append(dict(file=file,face=face,tile=[iy+1,ix+1],tiles=[ny,nx],size=list(im.size),
                                      sha256=sha(data),bytes=len(data),region=rect,url=url))
        rec=dict(id=rid,tier=row["tier"],split="dev",source_canvas=source["canvas"],source_size=[width,height],
                 credit=source["credit"],license=prov[rid]["photo_license"],images=images)
        if rid in old:assert old[rid]==rec,("changed crop bytes or metadata",rid)
        manifest.append(rec);print(rid,[(i["face"],i["size"],i["bytes"]) for i in images],flush=True)
        if not args.verify:save(OUT/"inputs.json",manifest+list(old[k] for k in old if k not in {r["id"] for r in manifest}))
    assert len({i["sha256"] for r in manifest for i in r["images"]})==sum(len(r["images"]) for r in manifest)
    if not args.verify:save(OUT/"inputs.json",manifest)
if __name__=="__main__":main()
