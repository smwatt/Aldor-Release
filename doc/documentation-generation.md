# Compiler documentation generation

`aldor -Ftex` generates a LaTeX fragment; `aldor -Fmd` generates Markdown.
Both use the compiler's resolved declarations, types and selected meanings.

```sh
aldor -Ftex -Fmd example.as
aldor -Fao -Ftex -Fmd example.as
aldor -Ftex -Fmd example.ao
```

The last command needs the object's normal semantic dependencies, without its
original source. Use the ordinary library search and selection options when
needed, for example `-Y/path/to/lib -laldor -lalgebra`. Documentation generation
does not execute the documented program or invoke a native compiler, TeX
processor, Markdown renderer or PDF tool. Source documentation alone stops
after semantic analysis, before FOAM generation and optimization.

The existing file-generation conventions apply:

```sh
mkdir documents
aldor -Rdocuments -Ftex -Fmd first.as second.as
aldor -Ftex=reference.tex -Fmd=reference.md example.ao
aldor -hF
```

Default filenames use the input basename and `.tex`/`.md`. An explicitly selected
filename is used directly. An output directory must already exist. Generated
documentation can be regenerated; an unrelated authored output or a collision
with the input/other selected products is refused. Use distinct output paths for
distinct units sharing a basename, and separate invocations when explicitly
naming each unit's outputs.

The document title and declaration anchors survive relocation or renaming of a
new AO. Anchor namespaces use the existing compiler file ID; distinct same-name
publication units can use the existing `-Wname` or `-Wprefix` conventions
consistently when compiling/documenting them. Changing that ID changes anchors.

## Documentary comments

`++++` introduces the file or a sequence of items. The sequence continues
until the next four-plus block at the same level or the end of the containing
block. Nested blocks can introduce their own sections. The enclosing section
resumes when the nested block ends. Section text appears once before the
items it introduces, in both source and compiled-object documentation.

`+++` precedes a declaration, definition or group, and `++` follows its
declaration or definition. A colon immediately after
the plus signs selects interpreted documentation. Without it, the content is
plain text. Consecutive lines form one block, controlled by its first introducer.
Attachment and interpretation are independent.

Interpreted documentation preserves Markdown structure, mathematical markup and
protected literal material. Explicit `\aldor{...}` references use ordinary compiler
lookup and overload selection; unresolved explicit references warn. The compiler
prints signatures and retains source argument names where supplied. It does not
invent names for anonymous arguments or propagate group comments to other members.

New objects retain the shared documentary occurrence view and references in an
optional extension to their existing documentation section. Existing 1.5.6
readers can still consume their semantic interfaces and executable code. Older
AO29 objects without the extension produce a warning and recover available
semantic signatures, exports, conditions and plain corpus comments. They cannot
recover lost file prose, interpretation modes, original source ordering or
occurrence-specific names/attachments. Unsupported older object formats keep
the normal rebuild diagnostic. Recompile from source to retain complete modern
documentation; a separate documentation file is not required.

## Rendering and manuals

LaTeX output is a fragment to include in a document. A downstream LuaLaTeX
wrapper can use `fontspec`, `amsmath`, `amssymb` and `hyperref`. Include the
fragment inside `\begin{document}`/`\end{document}`. Mathematical vocabulary and
fonts belong to the including document; arbitrary author TeX is preserved.
Markdown output retains mathematics for a reader supporting mathematical markup
and protects literal source examples.

The [mathematical notation tables](whats-new-1.5.11.md#mathematical-operators-and-punctuation)
list the Unicode characters supported in formulas. For example, a comment
can contain `$⟦f ∘ g⟧$`. The LuaLaTeX fragment supplies math-mode definitions
for the Unicode symbols. For Hoare brackets, white square brackets
and white braces it uses the enclosing document's delimiter commands when
available and otherwise builds fixed-size pairs from ordinary math fonts.
The circled operators `⊕ ⊖ ⊗ ⊘ ⊙` and turnstiles `⊢ ⊣ ⊨ ⫤ ⟚ ⟛` can be
written directly. The LuaLaTeX fragment supplies `\Dashv`, `\vDashv` and
`\vdashv` when the including document has no definitions for them.

In a plain formula, `$x \\ y$` gives the binary double backslash operator.
Both output formats use `\mathbin{\backslash\backslash}` to display it.
Use that spelling directly in more complex TeX. Formulas with TeX commands,
braces, alignment tabs, comments or line breaks are preserved verbatim.
In particular, `\\` still ends a row in `\begin{matrix}a\\b\end{matrix}`.
These definitions leave source code, literal text and operator names alone.

Individual compiler outputs remain separate from whole-library assembly.
The development driver `dev/tools/doc6-manuals.py` already invokes `-Ftex` and
`-Fmd`; it assembles complete Salli/Algebra manuals, contents and indexes and
populates the existing optional available-target catalogs for cross-unit links.
It requires a suitable library world. Its PDF rendering is downstream work;
PDF is not a compiler file type. No additional driver or intermediate format is
needed for DOC7.
