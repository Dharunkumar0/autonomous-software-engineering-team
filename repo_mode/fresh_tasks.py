"""Fresh, distinct authored repository tasks for final post-development evaluation."""
TASKS_FRESH=[
 ("shifts","Fix interval length and daily paid hours. Each interval is [start,end) in whole hours; reject end before start, allow zero length. Paid hours sum all intervals and subtract a nonnegative break, floored at zero.",
  {"intervals.py":"def length(start,end):\n    return end-start+1\n",
   "payroll.py":"from intervals import length\ndef paid_hours(shifts,break_hours):\n    return sum(length(a,b) for a,b in shifts)+break_hours\n"},
  "from intervals import length\nfrom payroll import paid_hours\nclass Public(unittest.TestCase):\n def test_length(self):self.assertEqual(length(8,12),4)\n def test_payroll(self):self.assertEqual(paid_hours([(8,12),(13,17)],1),7)\n",
  "from intervals import length\nfrom payroll import paid_hours\nclass Hidden(unittest.TestCase):\n def test_zero(self):self.assertEqual(length(5,5),0)\n def test_invalid(self):\n  with self.assertRaises(ValueError):length(8,5)\n def test_floor(self):self.assertEqual(paid_hours([(1,2)],5),0)\n def test_break(self):\n  with self.assertRaises(ValueError):paid_hours([(1,2)],-1)\n"),
 ("units","Fix Celsius-to-Fahrenheit conversion and converted readings. Fahrenheit is Celsius*9/5+32. Convert every reading, round each to one decimal, preserve input order, and return an empty list for empty input.",
  {"temperature.py":"def fahrenheit(c):\n    return c*5/9+32\n",
   "readings.py":"from temperature import fahrenheit\ndef converted(values):\n    return sorted(round(fahrenheit(x)) for x in values)\n"},
  "from temperature import fahrenheit\nfrom readings import converted\nclass Public(unittest.TestCase):\n def test_conversion(self):self.assertEqual(fahrenheit(100),212)\n def test_order(self):self.assertEqual(converted([10,0]),[50.0,32.0])\n",
  "from temperature import fahrenheit\nfrom readings import converted\nclass Hidden(unittest.TestCase):\n def test_negative(self):self.assertEqual(fahrenheit(-40),-40)\n def test_round(self):self.assertEqual(converted([0.25,1.2]),[32.5,34.2])\n def test_empty(self):self.assertEqual(converted([]),[])\n"),
 ("words","Fix text token normalization and frequency counting. Normalize case using lower(), strip whitespace and punctuation .,!?:; from each end. Ignore empty normalized tokens. Count occurrences in a dictionary.",
  {"normalize.py":"def token(value):\n    return value.strip()\n",
   "frequency.py":"from normalize import token\ndef counts(values):\n    out={}\n    for value in values:\n        out[token(value)]=1\n    return out\n"},
  "from normalize import token\nfrom frequency import counts\nclass Public(unittest.TestCase):\n def test_token(self):self.assertEqual(token(' Hello! '),'hello')\n def test_count(self):self.assertEqual(counts(['Tea','tea!']),{'tea':2})\n",
  "from normalize import token\nfrom frequency import counts\nclass Hidden(unittest.TestCase):\n def test_empty(self):self.assertEqual(counts(['!',' ']),{})\n def test_repeat(self):self.assertEqual(counts(['a','B','a',' b; ']),{'a':2,'b':2})\n def test_punctuation_inside(self):self.assertEqual(token('a,b'),'a,b')\n")
]
