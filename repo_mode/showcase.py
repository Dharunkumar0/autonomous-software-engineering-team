SHOWCASE=("arithmetic","Repair two functions. subtotal(price, quantity) must return price * quantity. total(price, quantity, fee) must return subtotal(price, quantity) + fee. Preserve the import and use the helper.",
 {"subtotal.py":"def subtotal(price, quantity):\n    return price + quantity\n",
  "billing.py":"from subtotal import subtotal\ndef total(price, quantity, fee):\n    return subtotal(price, quantity) - fee\n"},
 "from subtotal import subtotal\nfrom billing import total\nclass Public(unittest.TestCase):\n def test_subtotal(self):self.assertEqual(subtotal(5,3),15)\n def test_total(self):self.assertEqual(total(5,3,2),17)\n def test_total_zero(self):self.assertEqual(total(10,0,4),4)\n",
 "from subtotal import subtotal\nfrom billing import total\nclass Hidden(unittest.TestCase):\n def test_subtotal(self):self.assertEqual(subtotal(12,2),24)\n def test_total(self):self.assertEqual(total(7,4,3),31)\n def test_zero_fee(self):self.assertEqual(total(9,2,0),18)\n")
