import argparse
from . import rank,summary

def main():
    """Print the study summary and the model ranking for the requested year and loss."""
    p=argparse.ArgumentParser(description='GEOSCOPE aggregate results')
    p.add_argument('--year',type=int,choices=[2024,2025,2026],default=2026)
    p.add_argument('--metric',choices=['MAE','RMSE','QLIKE'],default='MAE')
    a=p.parse_args()
    print('2026 case study')
    for key,value in summary().items(): print(f'{key:40} {value:9.5f}')
    print(f'\n{a.year} price models ranked by {a.metric}')
    for row in rank(a.year,a.metric): print(f"{row['model']:20} {row[a.metric]:10.5f}")

if __name__=='__main__': main()
