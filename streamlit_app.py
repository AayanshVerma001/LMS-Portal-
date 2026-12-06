import sys
import os

# Add subfolder to Python path so database.py, mail_service.py & certificate_gen.py are found
SUBFOLDER = os.path.join(os.path.dirname(__file__), "Python Using LMS Portal GUI")
if os.path.exists(SUBFOLDER) and SUBFOLDER not in sys.path:
    sys.path.insert(0, SUBFOLDER)

import streamlit as st
import random
import string
import csv
import io
from datetime import datetime

import database as db
import mail_service as mailer
from certificate_gen import generate_certificate_file
