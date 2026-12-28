# Local-only training and evaluation. Download separately with fetch_xlr.py.
from encoder import *
from verify import verify
from train import train
from metrics import compare
if __name__=='__main__':
    assert valid(P/'model.safetensors',files['model.safetensors'])
    verify()
    cache()
    train()
    compare(True)
