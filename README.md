# Ontologies

Ontologies by [André Santos](https://github.com/andrefs), published at **[ontologies.andrefs.com](https://ontologies.andrefs.com)**.

| Ontology | What it describes | Version | Links | Licence |
|---|---|---|---|---|
| **[Judo Techniques](judo-techniques/)** | Judo techniques, their categories, combinations, counters and competition rulings | 0.0.1 | [Documentation](https://ontologies.andrefs.com/judo-techniques) · [Turtle](https://ontologies.andrefs.com/judo-techniques/judo-techniques.ttl) | [CC BY 4.0](judo-techniques/LICENSE) |

Each ontology has its own folder, with a README, a licence and all its releases.

## Addresses

Every ontology follows the same pattern:

| Address | What it is |
|---|---|
| `https://ontologies.andrefs.com/<name>` | Documentation for the latest version |
| `https://ontologies.andrefs.com/<name>#<Term>` | A term. Never contains a version number |
| `https://ontologies.andrefs.com/<name>/<name>.ttl` | The latest version, as Turtle |
| `https://ontologies.andrefs.com/<name>/vX.Y.Z/` | One release, which never changes |

The site runs on GitHub Pages, which can't choose a format for each visitor. **Tools such as Protégé should load the `.ttl` address**, not the documentation address.

## Repository layout

```
<name>/
├── README.md         introduction and examples
├── LICENSE
├── <name>.ttl        latest version
├── index.html        documentation (generated)
└── vX.Y.Z/           one folder per release
    ├── <name>.ttl
    └── index.html    (generated)
scripts/
└── build_pages.py    generates the documentation and the home page
```

## Publishing

**A new version of an ontology**

1. Put the file in `<name>/vX.Y.Z/<name>.ttl`, and copy it over `<name>/<name>.ttl`. Leave the Turtle files of earlier releases as they are.
2. Rebuild the pages. Don't edit the HTML by hand.
   ```sh
   pip install -r scripts/requirements.txt
   python scripts/build_pages.py
   ```
3. Update the version in the table above and in the ontology's README.

**A new ontology**

Create a folder with its README, licence and Turtle files, then follow the same steps and add a row to the table. The script finds the folder by itself, as long as the Turtle file has the same name as the folder. The file needs an `owl:Ontology` header with:

- `dcterms:title`, `dcterms:description`, `dcterms:created`, `dcterms:license` and `dc:creator`
- `owl:versionInfo` and `owl:versionIRI`
- `vann:preferredNamespacePrefix` and `vann:preferredNamespaceUri`

## Feedback

Found a mistake or missing something? [Open an issue](https://github.com/andrefs/ontologies/issues) and say which ontology it's about.
