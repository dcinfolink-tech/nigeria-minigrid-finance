* mg_crf.gms -- recompute CRF and replacement factors after disc_rate changes.
CRF = disc_rate*(1+disc_rate)**horizon / ((1+disc_rate)**horizon - 1);
RepPV_BAT = sum(k$(ord(k)*life_BAT < horizon), rep_BAT/(1+disc_rate)**(ord(k)*life_BAT));
RepPV_INV = sum(k$(ord(k)*life_INV < horizon), rep_INV/(1+disc_rate)**(ord(k)*life_INV));
