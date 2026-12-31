- [x] Verify that the copilot-instructions.md file in the .github directory is created.

- [x] Clarify Project Requirements - Python script for Space Engineers blueprint armor block replacement

- [x] Scaffold the Project - Manual file creation completed

- [x] Customize the Project - Full implementation with XML parsing and armor block mapping

- [x] Install Required Extensions - No extensions required for Python standard library project

- [x] Compile the Project - All tests passing (19/19)

- [x] Create and Run Task - Not applicable for command-line Python script

- [x] Launch the Project - Command-line usage documented in README.md

- [x] Ensure Documentation is Complete - README.md and all documentation files created

## Project Summary
Space Engineers Block Exchanger v2.0 (Meraby Labs) — A Python tool that scans Space Engineers blueprint files (bp.sbc) and converts armor blocks between light and heavy variants.

## Key Features
- 70 armor block mapping pairs (35 Large + 35 Small grid, including DLC/Decorative)
- Bidirectional conversion (light→heavy and heavy→light)
- Dry-run preview mode (CLI --dry-run + GUI Preview tab)
- Batch conversion of multiple blueprints
- Custom directory browser
- Automatic backup creation
- Meraby Labs branding (header logo 80px, subtitle, window icon, footer)
- Multi-format logo support (PNG/JPEG auto-detection in tools/convert_icon.py)
- No external dependencies (Python standard library only)
- Comprehensive test suite (19 unit tests across 5 classes)

## Usage
GUI: `python gui_standalone.py` or double-click `launch_gui.bat`
CLI: `python se_armor_replacer.py path/to/blueprint/bp.sbc`

<!--
## Execution Guidelines
PROGRESS TRACKING:
- If any tools are available to manage the above todo list, use it to track progress through this checklist.
- After completing each step, mark it complete and add a summary.
- Read current todo list status before starting each new step.

COMMUNICATION RULES:
- Avoid verbose explanations or printing full command outputs.
- If a step is skipped, state that briefly (e.g. "No extensions needed").
- Do not explain project structure unless asked.
- Keep explanations concise and focused.

DEVELOPMENT RULES:
- Use '.' as the working directory unless user specifies otherwise.
- Avoid adding media or external links unless explicitly requested.
- Use placeholders only with a note that they should be replaced.
- Use VS Code API tool only for VS Code extension projects.
- Once the project is created, it is already opened in Visual Studio Code—do not suggest commands to open this project in Visual Studio again.
- If the project setup information has additional rules, follow them strictly.

FOLDER CREATION RULES:
- Always use the current directory as the project root.
- If you are running any terminal commands, use the '.' argument to ensure that the current working directory is used ALWAYS.
- Do not create a new folder unless the user explicitly requests it besides a .vscode folder for a tasks.json file.
- If any of the scaffolding commands mention that the folder name is not correct, let the user know to create a new folder with the correct name and then reopen it again in vscode.

EXTENSION INSTALLATION RULES:
- Only install extension specified by the get_project_setup_info tool. DO NOT INSTALL any other extensions.

PROJECT CONTENT RULES:
- If the user has not specified project details, assume they want a "Hello World" project as a starting point.
- Avoid adding links of any type (URLs, files, folders, etc.) or integrations that are not explicitly required.
- Avoid generating images, videos, or any other media files unless explicitly requested.
- If you need to use any media assets as placeholders, let the user know that these are placeholders and should be replaced with the actual assets later.
- Ensure all generated components serve a clear purpose within the user's requested workflow.
- If a feature is assumed but not confirmed, prompt the user for clarification before including it.
- If you are working on a VS Code extension, use the VS Code API tool with a query to find relevant VS Code API references and samples related to that query.

TASK COMPLETION RULES:
- Your task is complete when:
  - Project is successfully scaffolded and compiled without errors
  - copilot-instructions.md file in the .github directory exists in the project
  - README.md file exists and is up to date
  - User is provided with clear instructions to debug/launch the project

Before starting a new task in the above plan, update progress in the plan.
-->
- Work through each checklist item systematically.
- Keep communication concise and focused.
- Follow development best practices.
