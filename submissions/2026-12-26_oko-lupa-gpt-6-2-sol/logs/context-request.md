Before finalizing your answer, please provide the CODE CONTEXT you used to generate the patch.

**Requirements:**
List ONLY the specific code sections from source files that you examined to create your patch.

**Format (strictly follow):**
Each entry must include:
- File: <file path relative to the repository root>
- Lines: <start_line>-<end_line>

**Example:**

File: src/core/handler.ext
Lines: 34-56

File: lib/utils.ext
Lines: 128-145

File: src/parser.ext
Lines: 67-89

**DO NOT include:**
- Explanations, reasoning, or commentary
- Error messages or debugging output
- Test code or test results
- Documentation or comments
- Any non-code content

Put this at the end of your final message, formatted as:

<PATCH_CONTEXT>
File: <file_path>
Lines: <start_line>-<end_line>

File: <file_path>
Lines: <start_line>-<end_line>
</PATCH_CONTEXT>

**CRITICAL:** Provide ONLY file paths and line ranges (no code snippets, no explanations) within <PATCH_CONTEXT> tags.
