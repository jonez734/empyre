# use bbsengine6.util.pluralize() and locale for numbers

[ ] read existing code, starting with town and look for places where
    pluralize can be used. the 'singular' and 'plural' keys of RESOURCES are to
    be used.
[ ] in places where it makes sense, use pluralize instead of assuming plural "1 coins"
    should be "1 coin"
[ ] make sure output of numbers uses locale (1,000 in en_US, 1.000 in other locales)
