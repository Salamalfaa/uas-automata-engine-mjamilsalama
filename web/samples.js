// Dihasilkan otomatis oleh python/build_web_samples.py - jangan diedit manual.
window.SAMPLES = [
 {
  "file": "serial_number.json",
  "config": {
   "name": "Validasi Nomor Seri Produk",
   "description": "Format LL-DDDD-L, contoh UH-2026-A (2 huruf kapital, strip, 4 digit, strip, 1 huruf kapital).",
   "type": "DFA",
   "classes": {
    "L": [
     "A-Z"
    ],
    "D": [
     "0-9"
    ]
   },
   "alphabet": [
    "@L",
    "@D",
    "-"
   ],
   "states": [
    "q0",
    "q1",
    "q2",
    "q3",
    "q4",
    "q5",
    "q6",
    "q7",
    "q8",
    "q9"
   ],
   "start": "q0",
   "accept": [
    "q9"
   ],
   "transitions": {
    "q0": {
     "@L": "q1"
    },
    "q1": {
     "@L": "q2"
    },
    "q2": {
     "-": "q3"
    },
    "q3": {
     "@D": "q4"
    },
    "q4": {
     "@D": "q5"
    },
    "q5": {
     "@D": "q6"
    },
    "q6": {
     "@D": "q7"
    },
    "q7": {
     "-": "q8"
    },
    "q8": {
     "@L": "q9"
    }
   }
  }
 },
 {
  "file": "ticket_code.json",
  "config": {
   "name": "Validasi Kode Tiket",
   "description": "Format TKT diikuti 2 sampai 4 digit, contoh TKT123. Lebih dari 4 digit memicu dead state.",
   "type": "DFA",
   "classes": {
    "D": [
     "0-9"
    ]
   },
   "alphabet": [
    "T",
    "K",
    "@D"
   ],
   "states": [
    "t0",
    "t1",
    "t2",
    "t3",
    "t4",
    "t5",
    "t6",
    "t7"
   ],
   "start": "t0",
   "accept": [
    "t5",
    "t6",
    "t7"
   ],
   "transitions": {
    "t0": {
     "T": "t1"
    },
    "t1": {
     "K": "t2"
    },
    "t2": {
     "T": "t3"
    },
    "t3": {
     "@D": "t4"
    },
    "t4": {
     "@D": "t5"
    },
    "t5": {
     "@D": "t6"
    },
    "t6": {
     "@D": "t7"
    }
   }
  }
 },
 {
  "file": "vending_machine.json",
  "config": {
   "name": "Vending Machine (harga Rp3.000)",
   "description": "Simbol 1 = koin Rp1.000, 2 = koin Rp2.000, P = tombol beli. Barang keluar bila total minimal Rp3.000 saat P ditekan.",
   "type": "DFA",
   "alphabet": [
    "1",
    "2",
    "P"
   ],
   "states": [
    "s0",
    "s1",
    "s2",
    "s3",
    "s4"
   ],
   "start": "s0",
   "accept": [
    "s4"
   ],
   "transitions": {
    "s0": {
     "1": "s1",
     "2": "s2"
    },
    "s1": {
     "1": "s2",
     "2": "s3"
    },
    "s2": {
     "1": "s3",
     "2": "s3"
    },
    "s3": {
     "1": "s3",
     "2": "s3",
     "P": "s4"
    }
   }
  }
 },
 {
  "file": "parity_odd.json",
  "config": {
   "name": "Pariti Ganjil (materi FSA)",
   "description": "Menerima string biner dengan jumlah angka 1 ganjil. Contoh materi: 1101 diterima, 101 ditolak.",
   "type": "DFA",
   "alphabet": [
    "0",
    "1"
   ],
   "states": [
    "Even",
    "Odd"
   ],
   "start": "Even",
   "accept": [
    "Odd"
   ],
   "transitions": {
    "Even": {
     "0": "Even",
     "1": "Odd"
    },
    "Odd": {
     "0": "Odd",
     "1": "Even"
    }
   }
  }
 },
 {
  "file": "nfa_ends_01.json",
  "config": {
   "name": "NFA Berakhiran 01 (materi FSA)",
   "description": "M = ({q0,q1,q2},{0,1},δ,q0,{q2}). Menerima string biner yang diakhiri 01. Contoh materi: 00101 diterima.",
   "type": "NFA",
   "alphabet": [
    "0",
    "1"
   ],
   "states": [
    "q0",
    "q1",
    "q2"
   ],
   "start": "q0",
   "accept": [
    "q2"
   ],
   "transitions": {
    "q0": {
     "0": [
      "q0",
      "q1"
     ],
     "1": [
      "q0"
     ]
    },
    "q1": {
     "1": [
      "q2"
     ]
    }
   }
  }
 },
 {
  "file": "nfa_epsilon.json",
  "config": {
   "name": "ε-NFA a(a*b | b*b) (materi Bahasa Reguler)",
   "description": "Sesuai FSA pada materi: S→aA, A→B|C, B→aB|b, C→bC|b. Memakai ε-move dari q1 ke q2 dan q3.",
   "type": "NFA",
   "alphabet": [
    "a",
    "b"
   ],
   "states": [
    "q0",
    "q1",
    "q2",
    "q3",
    "q4"
   ],
   "start": "q0",
   "accept": [
    "q4"
   ],
   "transitions": {
    "q0": {
     "a": [
      "q1"
     ]
    },
    "q1": {
     "ε": [
      "q2",
      "q3"
     ]
    },
    "q2": {
     "a": [
      "q2"
     ],
     "b": [
      "q4"
     ]
    },
    "q3": {
     "b": [
      "q3",
      "q4"
     ]
    }
   }
  }
 },
 {
  "file": "redundant_dfa.json",
  "config": {
   "name": "DFA Redundan (demo minimisasi)",
   "description": "Pariti ganjil dengan state ganda (e1≡e2, o1≡o2) dan satu state tak terjangkau (x). Minimisasi menghasilkan 2 state.",
   "type": "DFA",
   "alphabet": [
    "0",
    "1"
   ],
   "states": [
    "e1",
    "e2",
    "o1",
    "o2",
    "x"
   ],
   "start": "e1",
   "accept": [
    "o1",
    "o2"
   ],
   "transitions": {
    "e1": {
     "0": "e2",
     "1": "o1"
    },
    "e2": {
     "0": "e1",
     "1": "o2"
    },
    "o1": {
     "0": "o2",
     "1": "e1"
    },
    "o2": {
     "0": "o1",
     "1": "e2"
    },
    "x": {
     "0": "e1",
     "1": "o1"
    }
   }
  }
 }
];
