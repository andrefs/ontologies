# Judo Techniques

A vocabulary for describing judo techniques and how they relate to each other.

**Version 0.0.1** · [Documentation](https://ontologies.andrefs.com/judo-techniques) · [Turtle](https://ontologies.andrefs.com/judo-techniques/judo-techniques.ttl) · [CC BY 4.0](LICENSE)

You can use it to record:

- **Techniques**, with their names in Japanese and English, suitable grips and off-balancing direction (*kuzushi*)
- **Combinations** (*renraku-waza*), as ordered steps, and **counters**
- **Rulings**: whether a technique is allowed, restricted or banned under a given rule set, and when

It comes with 12 technique categories, such as foot techniques (*ashi-waza*, 足技), based on the Kodokan classification. **It doesn't include the techniques themselves yet**, only the structure for describing them.

It uses [SKOS](https://www.w3.org/TR/skos-reference/) for names and categories, and [SHACL](https://www.w3.org/TR/shacl/) for rules, so you can check your data against it.

> This is an early release, and terms may still change. It is a personal project, not affiliated with the Kodokan or the International Judo Federation.

## Example

```turtle
@prefix judo: <https://ontologies.andrefs.com/judo-techniques#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix ex:   <https://example.org/judo/> .

ex:uchi-mata a judo:FootTechnique ;
    skos:prefLabel "Uchi-mata"@ja-Latn, "内股"@ja, "Inner thigh throw"@en ;
    skos:broader judo:FootTechnique ;
    skos:inScheme judo:kodokan ;
    judo:offBalancingDirection "front" .
```

To check your data, with `pip install pyshacl`:

```python
from pyshacl import validate
from rdflib import Graph

ontology = Graph().parse("https://ontologies.andrefs.com/judo-techniques/judo-techniques.ttl")
data = Graph().parse("my-techniques.ttl")

conforms, _, report = validate(data + ontology, shacl_graph=ontology)
print(report)
```

## Citing

> André Santos. *Judo Techniques*, version 0.0.1. 2026. https://ontologies.andrefs.com/judo-techniques/v0.0.1/
