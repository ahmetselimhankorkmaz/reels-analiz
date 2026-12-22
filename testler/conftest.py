import os
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(KOK), str(KOK / 'bulut')]
os.environ.update(POOL='test/havuz', POOL_KEY='test-anahtari', APP_PIN='123456')
