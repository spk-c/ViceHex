"""Import one supported garment from a compatible decrypted reference JSAV.

Read-only listing is the default. Writes always require a new output file.
This experimental tool never changes the donor or target source.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
import local_analysis as la
import wardrobe
import featurelib as fl
import money


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target',type=Path)
    parser.add_argument('donor',type=Path)
    parser.add_argument('--character',choices=('lucia','jason'),required=True)
    parser.add_argument('--item',type=lambda x:int(x,16))
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if (args.item is None)!=(args.output is None):
        parser.error('--item and --output must be supplied together')
    try:
        target,_=la.read(args.target)
        donor,_=la.read(args.donor)
        if args.item is None:
            print(json.dumps(wardrobe.donor_options(target,donor,args.character),indent=2))
            return
        out=wardrobe.import_one(target,donor,args.character,args.item)
        # Exclusive create, including if a source alias is supplied.
        with args.output.open('xb') as f:
            f.write(out)
        print('New decrypted JSAV written. Experimental, not verified in-game.')
    except (OSError,ValueError,TypeError,KeyError,IndexError,fl.FeatureError,money.SaveError) as e:
        parser.exit(1,'Import refused: '+str(e)+'\n')


if __name__=='__main__':main()
