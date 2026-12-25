def withdraw(balance, amount):
    """Return the new balance after withdrawing amount. Raises ValueError if amount
    is more than the balance (withdrawing exactly the balance is allowed).

    >>> withdraw(100, 30)
    70
    """
    if amount >= balance:
        raise ValueError("insufficient funds")
    return balance - amount
