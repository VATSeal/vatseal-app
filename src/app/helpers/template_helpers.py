"""Helpers for templates"""
import htmlmin
from flask import render_template

def render_template_minified(template_name_or_list, **context):
    """
    Renders a template and minifies the resulting HTML.

    Args:
        template_name_or_list (str or list): The name of the template to be rendered, or a list of template names.
        **context: Arbitrary keyword arguments representing the context to be passed to the template.

    Returns:
        str: The minified HTML content of the rendered template.
    """
    html = render_template(template_name_or_list, **context)
    minified_html = htmlmin.minify(html)
    return minified_html

## For console output
print(" - Loaded module : "+__name__)
