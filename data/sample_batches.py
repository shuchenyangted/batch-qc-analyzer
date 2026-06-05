"""
Sample data: 3 batches of a caffeine assay with QC replicates.
Each batch = 3 replicate injections of the same QC sample + calibration check.
"""

batch_01 = [
    # QC replicate injections
    {'name': 'Caffeine QC', 'rt': 2.625, 'area': 3205.1, 'height': 285.0, 'amount': 203.1, 'type': 'QC'},
    {'name': 'Caffeine QC', 'rt': 2.627, 'area': 3211.3, 'height': 286.1, 'amount': 203.5, 'type': 'QC'},
    {'name': 'Caffeine QC', 'rt': 2.626, 'area': 3198.7, 'height': 284.2, 'amount': 202.7, 'type': 'QC'},
    # Calibration check
    {'name': 'Caffeine Std', 'rt': 2.623, 'area': 7875.0, 'height': 700.2, 'amount': 500.0, 'type': 'Std'},
]

batch_02 = [
    {'name': 'Caffeine QC', 'rt': 2.630, 'area': 3210.8, 'height': 287.2, 'amount': 203.8, 'type': 'QC'},
    {'name': 'Caffeine QC', 'rt': 2.632, 'area': 3200.2, 'height': 285.8, 'amount': 203.0, 'type': 'QC'},
    {'name': 'Caffeine QC', 'rt': 2.629, 'area': 3215.0, 'height': 286.9, 'amount': 204.1, 'type': 'QC'},
    {'name': 'Caffeine Std', 'rt': 2.625, 'area': 7880.3, 'height': 701.5, 'amount': 500.2, 'type': 'Std'},
]

batch_03 = [
    {'name': 'Caffeine QC', 'rt': 2.628, 'area': 3198.7, 'height': 284.1, 'amount': 202.5, 'type': 'QC'},
    {'name': 'Caffeine QC', 'rt': 2.630, 'area': 3207.5, 'height': 285.3, 'amount': 203.3, 'type': 'QC'},
    {'name': 'Caffeine QC', 'rt': 2.627, 'area': 3193.2, 'height': 283.8, 'amount': 202.1, 'type': 'QC'},
    {'name': 'Caffeine Std', 'rt': 2.624, 'area': 7872.8, 'height': 699.8, 'amount': 499.7, 'type': 'Std'},
]
