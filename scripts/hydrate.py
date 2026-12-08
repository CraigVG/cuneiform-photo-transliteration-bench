"""Rebuild frozen public JPEGs from the institution's photographed views; verify every byte."""
import argparse
import io
import sys
import time
from pathlib import Path
import requests
from PIL import Image,ImageOps
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"harness"))
from common import DATA,load,sha
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=DATA/"photos")
    parser.add_argument("--track",choices=["main","converted","witness","split","join"],action="append")
    parser.add_argument("--limit",type=int)
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    n=0
    for track in args.track or ["main","converted","witness","split","join"]:
        sources=load(DATA/"provenance"/(track+".json"))
        for prompt in load(DATA/"prompts"/(track+".json")):
            ref=sources[prompt["id"]]
            for i,img in enumerate(prompt["images"]):
                dest=args.output/img["file"]
                if dest.is_file():
                    if sha(dest.read_bytes())!=img["sha256"]:raise ValueError(f"mismatched existing photo {dest}")
                    continue
                time.sleep(.18)
                url=ref["photos"][i]["url"]
                r=requests.get(url,timeout=60);r.raise_for_status()
                with Image.open(io.BytesIO(r.content)) as original:
                    view=ImageOps.exif_transpose(original).convert("RGB")
                    if track=="split":view=view.crop(ref["crop"])
                    encoded=io.BytesIO();view.save(encoded,"JPEG",quality=94,subsampling=0)
                data=encoded.getvalue()
                if sha(data)!=img["sha256"]:raise ValueError(f"source or JPEG encoder changed for {url}")
                dest.write_bytes(data);n+=1
                if args.limit and n>=args.limit:return
    print(n,"images downloaded")
if __name__=="__main__":main()
