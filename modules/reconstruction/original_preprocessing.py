"""Preprocessing transcribed mechanically from the December 2025 source.
Only the old data-loading assignment is removed. The original stopword
concatenations and phrase ordering are intentionally preserved.
"""
import nltk
import pandas as pd
import re
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import WordNetLemmatizer
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.decomposition import LatentDirichletAllocation
custom_stopwords = ['may', 'like', 'one', 'would', 'also', 'many', 'new', 'pdf', 'http', 'see', 'available', 'gov', 'want', 'use', 'speech', 'eu', 'european', 'fed', 'ecb', 'boe', 'europe', 'sepa', 'euro', 'mpc', 'need', '2014', '2015', '2016', '2017', '2018', '20192020', '2021', '2006', '2007', '2008', '2009', '2010', '20112012', '2013']
all_stopwords = set(stopwords.words('english')).union(set(custom_stopwords))
spelling_map = {'labour': 'labor', 'behaviour': 'behavior', 'favour': 'favor', 'honour': 'honor', 'endeavour': 'endeavor', 'neighbour': 'neighbor', 'centre': 'center', 'metre': 'meter', 'litre': 'liter', 'fibre': 'fiber', 'stabilise': 'stabilize', 'normalise': 'normalize', 'monetise': 'monetize', 'capitalise': 'capitalize', 'emphasise': 'emphasize', 'maximise': 'maximize', 'minimise': 'minimize', 'organise': 'organize', 'recognise': 'recognize', 'modelling': 'modeling', 'signalling': 'signaling', 'travelling': 'traveling', 'cancelled': 'canceled', 'programme': 'program', 'cheque': 'check', 'ageing': 'aging', 'sceptical': 'skeptical'}
n_grams = ['Monetary policy', 'Federal Reserve', 'Interest rate', 'Financial stability', 'Quantitative easing', 'Economic growth', 'Inflation rate', 'Open market operations', 'Monetary base', 'Reserve requirements', 'Bank supervision', 'Systemic risk', 'Capital adequacy', 'Liquidity provision', 'Discount window', 'Financial crisis', 'Macroprudential policy', 'Price stability', 'Money supply', 'Asset purchases', 'Nominal anchor', 'Phillips curve', 'Inflation targeting', 'Monetary transmission', 'Neutral interest rate', 'Forward guidance', 'Taylor rule', 'Exchange rate peg', 'Nominal GDP targeting', 'Natural rate hypothesis', 'Dual mandate', 'Lender of last resort', 'Seigniorage revenue', 'Fiscal dominance', 'Balance sheet channel', 'Balance sheet', 'Time inconsistency', 'Interest rate smoothing', 'Expectations hypothesis', 'Risk-weighted assets', 'Endogenous Money', 'Policy normalization', 'Dot plot', 'Rate hike', 'Forward projections', 'FOMC statement', 'Economic outlook', 'Policy rate', 'Rate decision', 'Meeting minutes', 'Press conference', 'Rate expectations', 'Monetary accommodation', 'Balance sheet runoff', 'Market reaction', 'Policy stance', 'Interest rate path', 'Policy framework', 'Target range', 'Growth projections', 'Federal funds rate', 'Unemployment rate', 'Labor market', 'Job creation', 'Full employment', 'Wage growth', 'Labor force participation', 'Structural unemployment', 'Natural rate of unemployment', 'Employment conditions', 'Jobless claims', 'Fiscal stimulus', 'Budget deficit', 'Government spending', 'Tax policy', 'Debt ceiling', 'Public debt', 'Deficit spending', 'Fiscal responsibility', 'Tax cuts', 'Automatic stabilizers', 'Policy expectations', 'Rate path', 'Future guidance', 'Conditional guidance', 'Commitment to transparency', 'Expectations management', 'Interest rate expectations', 'Time-dependent guidance', 'Outcome-based guidance', 'capital reform', 'bank regulation', 'financial inclusion', 'stress test']

def preprocess_text(text):
    lemmatizer = WordNetLemmatizer()
    text = str(text).lower()
    for uk, us in spelling_map.items():
        text = re.sub(f'\\b{re.escape(uk)}\\b', us, text)
    for phrase in n_grams:
        text = re.sub('\\b' + re.escape(phrase.lower()) + '\\b', phrase.lower().replace(' ', '_'), text)
    tokens = word_tokenize(text)
    tokens = [t for t in tokens if len(t) > 2 and t not in all_stopwords]
    lemmatized_tokens = [lemmatizer.lemmatize(t) for t in tokens]
    return lemmatized_tokens
