def discounted(price, percent):
    """The price after taking off `percent` percent of it. 10 percent off 50 is 45."""
    return price - price * percent / 100
