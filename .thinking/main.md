# Public showcase sanitization

## Problem Framing

Ahmed asked to review all public repositories for sensitive personal or work information and decide whether anything should be removed or made private.

## Approach

After making one non-showcase repository private, Ahmed chose to keep Khalil and the other five showcase repositories public and sanitize them instead.

## Key Decisions

The AI Thinking Partner Evals Framework remains public. Intentional authorship stays, while organization-specific email addresses, machine-specific paths, internal defaults, system names, implementation notes, and workplace-derived rubric examples are replaced with portable configuration and generic examples.

## Pivot

The original review considered making exposed repositories private. Ahmed clarified that the six showcase repositories should remain public, changing the work from visibility changes to repository-by-repository sanitization.

## Outcome

The proposed changes preserve the evaluation engine while making its defaults, documentation, hooks, pipeline checks, MCP checks, golden-topic extraction, and rubrics suitable for a public repository.

<details>
<summary>Raw prompts</summary>

- "go through all my public repos on Github and tell me if there is an sensitive personal or work information that I should remove or if I should make any of the repos provate"
- "no the account is ahmedkhaledmohamed"
- "I made [private repository] private.. I want you to put a plan to sanitise everything else you found"
- "ok my goal is to keep khalil and the rest of the 5 public for showcasing thats why I suggested sanitising but not make them private.."
- "approved"

</details>
