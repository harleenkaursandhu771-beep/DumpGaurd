"""Quick test to validate the HTML structure of dg.html"""
import re

with open("dg.html", "r", encoding="utf-8") as f:
    html = f.read()

print("=== HTML Structure Check ===")
print(f"File size: {len(html)} bytes")
print(f"Has v-cloak: {'v-cloak' in html}")
print(f"Has loading-screen: {'loading-screen' in html}")
print(f"Has error-screen: {'error-screen' in html}")
print(f"Has window.onerror: {'window.onerror' in html}")
print(f"Has try/catch: {'try {' in html}")

# Count tags
open_divs = len(re.findall(r'<div[\s>]', html))
close_divs = len(re.findall(r'</div>', html))
print(f"\nDiv tags: {open_divs} open, {close_divs} close {'OK' if open_divs == close_divs else 'MISMATCH!'}")

open_templates = len(re.findall(r'<template[\s>]', html))
close_templates = len(re.findall(r'</template>', html))
print(f"Template tags: {open_templates} open, {close_templates} close {'OK' if open_templates == close_templates else 'MISMATCH!'}")

# Check script block
script_match = re.search(r'<script>(.*?)</script>', html, re.DOTALL)
if script_match:
    js = script_match.group(1)
    print(f"\nScript block size: {len(js)} chars")
    
    # Check brace balance
    opens = js.count('{')
    closes = js.count('}')
    print(f"Braces: {opens} open, {closes} close {'OK' if opens == closes else 'MISMATCH!'}")
    
    parens_open = js.count('(')
    parens_close = js.count(')')
    print(f"Parens: {parens_open} open, {parens_close} close {'OK' if parens_open == parens_close else 'MISMATCH!'}")
    
    brackets_open = js.count('[')
    brackets_close = js.count(']')
    print(f"Brackets: {brackets_open} open, {brackets_close} close {'OK' if brackets_open == brackets_close else 'MISMATCH!'}")
else:
    print("\nERROR: No script block found!")

# Check for the specific v-cloak issue
if 'v-cloak' in html:
    print("\nWARNING: v-cloak is still present - this can cause blank screen if Vue fails to mount")
