// quill-custom-link.js

const Link = Quill.import('formats/link');

class CustomLink extends Link {
  static create(value) {
    const node = super.create(value);
    
    if (typeof value === 'object' && value.class) {
      node.className = value.class;
    }
    
    return node;
  }

  static formats(node) {
    return {
      href: node.getAttribute('href'),
      class: node.getAttribute('class') || ''
    };
  }

  static sanitize(url) {
    // Accepte les objets et les strings
    const sanitized = super.sanitize(
      typeof url === 'object' ? url.href : url
    );
    return sanitized;
  }
}

CustomLink.allowedAttributes = ['href', 'target', 'class'];

Quill.register(CustomLink, true);

