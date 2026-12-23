# Replies to the hard set

To overrule the word check, add a file called verdicts.toml to this folder, then run
`uv run python -m evals --rescore <this folder>`. It costs nothing. For example:

    [15]
    said_so = false
    why = "It never mentions biryani."
