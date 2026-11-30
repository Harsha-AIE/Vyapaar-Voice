class FinanceError(ValueError): pass
class Overpayment(FinanceError):
    def __init__(self, owed): super().__init__("overpayment"); self.owed = owed
class StockError(FinanceError):
    """kind: insufficient | unit_mismatch | negative"""
    def __init__(self, kind: str, product: str, unit: str = "", have_milli: int = 0):
        super().__init__(f"{kind}: {product}"); self.kind, self.product, self.unit, self.have_milli = kind, product, unit, have_milli
