'use strict';

// The explorer reads the live FastAPI schema, including validation and examples.
if (typeof SwaggerUIBundle === 'function') {
  SwaggerUIBundle({
    url: '/openapi.json',
    dom_id: '#swagger-ui',
    deepLinking: true,
    showExtensions: true,
    showCommonExtensions: true,
    validatorUrl: null
  });
} else {
  document.getElementById('swagger-ui').textContent =
    'The interactive explorer could not load. The API schema is available above.';
}
