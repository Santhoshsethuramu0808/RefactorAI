"""
UI Generator Blueprint - Stitch-inspired UI/UX code generation
Generates React/Vue/HTML components, color palettes, layouts, and more
"""

from flask import Blueprint, request, jsonify, stream_with_context, Response
from flask_jwt_extended import jwt_required, get_jwt_identity
import requests
from datetime import datetime
import json
import re

ui_generator_bp = Blueprint('ui_generator', __name__)

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"


def send_sse_event(event_type, data):
    """Format data as SSE event"""
    data_str = json.dumps(data).replace('\n', '\\n')
    return f"event: {event_type}\ndata: {data_str}\n\n"


# ============================================
# QUICK WINS: Component Generator
# ============================================

@ui_generator_bp.route('/generate-component', methods=['POST'])
@jwt_required()
def generate_ui_component():
    """
    Generate UI component from natural language description

    Request Body:
    {
        "description": "A responsive card component with image, title, and button",
        "framework": "react" | "vue" | "html",
        "style_framework": "bootstrap" | "tailwind" | "css-modules"
    }

    Response:
    {
        "component_code": "...",
        "styles": "...",
        "preview_html": "...",
        "usage_example": "..."
    }
    """
    data = request.get_json()
    user_id = get_jwt_identity()
    description = data.get('description')
    framework = data.get('framework', 'react')
    style_framework = data.get('style_framework', 'bootstrap')
    groq_api_key = data.get('groq_api_key')

    if not groq_api_key:
        return jsonify({'error': 'Groq API key is required'}), 400

    if not description:
        return jsonify({'error': 'Description is required'}), 400

    # Build framework-specific system prompt
    framework_prompts = {
        'react': """You are an expert React component generator.
Generate clean, production-ready React components following these rules:
- Use functional components with hooks (useState, useEffect)
- Include proper TypeScript interfaces if requested
- Follow React best practices (avoid inline functions in render, memoize expensive operations)
- Include inline styles or use {} CSS classes
- Add proper PropTypes or TypeScript
- Make components reusable and composable
- Include accessibility attributes (aria-labels, semantic HTML)
- Include usage example in comments
- Handle loading and error states""",
        'vue': """You are an expert Vue.js component generator.
Generate clean Vue 3 components following these rules:
- Use Composition API with <script setup>
- Include proper TypeScript interfaces
- Follow Vue 3 best practices
- Use scoped CSS or Tailwind classes
- Make components reusable
- Include props and emits definitions
- Add accessibility attributes
- Include usage example in comments""",
        'html': """You are an expert HTML/CSS component generator.
Generate clean, production-ready HTML/CSS components following these rules:
- Use semantic HTML5 elements
- Include responsive design with CSS Grid/Flexbox
- Follow modern CSS best practices
- Make components accessible (ARIA attributes, keyboard navigation)
- Include usage example in comments
- Handle mobile-first design"""
    }

    system_prompt = framework_prompts.get(framework, framework_prompts['react'])

    try:
        # Call Groq API
        headers = {
            'Authorization': f'Bearer {groq_api_key}',
            'Content-Type': 'application/json'
        }

        payload = {
            'model': 'llama-3.3-70b-versatile',
            'messages': [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': f"Framework: {framework}\nStyle Framework: {style_framework}\n\nTask: {description}"}
            ],
            'temperature': 0.3,
            'max_tokens': 4096
        }

        response = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()

        result = response.json()
        generated_code = result['choices'][0]['message']['content']

        # Extract code if it's in markdown code blocks
        if '```' in generated_code:
            lines = generated_code.split('\n')
            code_started = False
            code_lines = []
            for line in lines:
                if line.strip().startswith('```'):
                    if not code_started:
                        code_started = True
                        continue
                    else:
                        break
                if code_started:
                    code_lines.append(line)
            generated_code = '\n'.join(code_lines)

        # Save generation history
        from utils.mongodb_utils import get_ui_generations_collection
        from bson import ObjectId

        collection = get_ui_generations_collection()
        collection.insert_one({
            'user_id': ObjectId(user_id) if isinstance(user_id, str) else user_id,
            'type': 'component',
            'description': description,
            'framework': framework,
            'style_framework': style_framework,
            'generated_code': generated_code,
            'model_used': 'llama-3.3-70b-versatile',
            'created_at': datetime.utcnow()
        })

        # Generate preview HTML
        preview_html = generate_preview_html(generated_code, framework, style_framework)

        return jsonify({
            'component_code': generated_code,
            'styles': style_framework,
            'preview_html': preview_html,
            'framework': framework
        })

    except requests.exceptions.RequestException as e:
        return jsonify({'error': f'Groq API error: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': f'Error generating component: {str(e)}'}), 500


def generate_preview_html(code, framework, style_framework):
    """Generate simple HTML preview for the component"""
    if framework == 'react':
        # For React, wrap in a basic React render
        return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Component Preview</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <script src="https://unpkg.com/react@18/umd/react.development.js"></script>
    <script src="https://unpkg.com/react-dom@18/umd/react-dom.development.js"></script>
    <script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
    <style>
        body {{ padding: 20px; background: #f5f5f5; }}
        .preview-container {{ background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
    </style>
</head>
<body>
    <div class="preview-container">
        <script type="text/babel">
            const {{ useState, useEffect }} = React;
            function PreviewComponent() {{
                {code}
            }}
            ReactDOM.createRoot(document.querySelector('.preview-container')).render(<PreviewComponent />);
        </script>
    </div>
</body>
</html>"""
    else:
        # For Vue/HTML, simpler wrapper
        return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Component Preview</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body {{ padding: 20px; background: #f5f5f5; }}
        .preview-container {{ background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
    </style>
</head>
<body>
    <div class="preview-container">
        {code}
    </div>
</body>
</html>"""


# ============================================
# QUICK WINS: Color Palette Generator
# ============================================

@ui_generator_bp.route('/palette/generate', methods=['POST'])
@jwt_required()
def generate_palette():
    """
    Generate color palette from description or image analysis

    Request Body:
    {
        "description": "A calm, professional color scheme for a banking app",
        "source_type": "description" | "image",
        "image_url": "..." // optional
    }

    Response:
    {
        "palette": {
            "primary": "#2563eb",
            "secondary": "#64748b",
            ...
        },
        "css_variables": ":root { ... }",
        "tailwind_config": "{ ... }"
    }
    """
    data = request.get_json()
    user_id = get_jwt_identity()
    description = data.get('description', 'professional, modern color scheme')
    source_type = data.get('source_type', 'description')
    groq_api_key = data.get('groq_api_key')

    if not groq_api_key:
        return jsonify({'error': 'Groq API key is required'}), 400

    system_prompt = """You are an expert color palette generator.
Generate a professional color palette with these colors: primary, secondary, accent, background, text, success, warning, error.
Follow these rules:
- Use harmonious color theory (complementary, analogous, or triadic schemes)
- Ensure proper contrast ratios for accessibility (WCAG AA minimum)
- Return ONLY a valid JSON object with hex color codes
- Do not include explanations or markdown formatting

JSON format:
{
    "primary": "#RRGGBB",
    "secondary": "#RRGGBB",
    "accent": "#RRGGBB",
    "background": "#RRGGBB",
    "text": "#RRGGBB",
    "success": "#RRGGBB",
    "warning": "#RRGGBB",
    "error": "#RRGGBB"
}"""

    try:
        response = requests.post(GROQ_API_URL, headers={
            'Authorization': f'Bearer {groq_api_key}',
            'Content-Type': 'application/json'
        }, json={
            'model': 'llama-3.3-70b-versatile',
            'messages': [
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': f"Description: {description}"}
            ],
            'temperature': 0.7,
            'max_tokens': 500
        }, timeout=30)

        response.raise_for_status()
        result = response.json()

        content = result['choices'][0]['message']['content']
        palette = extract_palette_json(content)

        # Generate CSS variables
        css_variables = generate_css_variables(palette)

        # Generate Tailwind config
        tailwind_config = generate_tailwind_config(palette)

        # Save to MongoDB
        from utils.mongodb_utils import get_color_palettes_collection
        from bson import ObjectId

        get_color_palettes_collection().insert_one({
            'user_id': ObjectId(user_id) if isinstance(user_id, str) else user_id,
            'description': description,
            'source_type': source_type,
            'colors': palette,
            'css_variables': css_variables,
            'created_at': datetime.utcnow()
        })

        return jsonify({
            'palette': palette,
            'css_variables': css_variables,
            'tailwind_config': tailwind_config
        })

    except requests.exceptions.RequestException as e:
        return jsonify({'error': f'Groq API error: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': f'Error generating palette: {str(e)}'}), 500


def extract_palette_json(content):
    """Extract JSON palette from AI response"""
    # Try to find JSON object in the response
    match = re.search(r'\{[^}]+\}', content, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass

    # Fallback to default professional palette
    return {
        'primary': '#2563eb',
        'secondary': '#64748b',
        'accent': '#0ea5e9',
        'background': '#f8fafc',
        'text': '#0f172a',
        'success': '#22c55e',
        'warning': '#f59e0b',
        'error': '#ef4444'
    }


def generate_css_variables(palette):
    """Generate CSS variables from palette"""
    vars = ':root {\n'
    for key, value in palette.items():
        vars += f'  --{key}: {value};\n'
    vars += '}'
    return vars


def generate_tailwind_config(palette):
    """Generate Tailwind config from palette"""
    return f"""{{
  theme: {{
    extend: {{
      colors: {{
        primary: '{palette['primary']}',
        secondary: '{palette['secondary']}',
        accent: '{palette['accent']}',
        success: '{palette['success']}',
        warning: '{palette['warning']}',
        error: '{palette['error']}',
        background: '{palette['background']}',
        text: '{palette['text']}'
      }}
    }}
  }}
}}"""


# ============================================
# QUICK WINS: Layout Suggestion Engine
# ============================================

@ui_generator_bp.route('/layouts/suggest', methods=['POST'])
@jwt_required()
def suggest_layout():
    """
    Get AI-suggested layouts for specific use cases

    Request Body:
    {
        "use_case": "dashboard" | "e-commerce" | "blog" | "portfolio" | "admin",
        "sections": ["header", "sidebar", "main", "footer"],
        "device": "desktop" | "tablet" | "mobile"
    }

    Response:
    {
        "layout": {
            "name": "Classic Dashboard Layout",
            "description": "...",
            "components": [...],
            "css_grid": "...",
            "responsive_breakpoints": {...}
        },
        "alternatives": [...]
    }
    """
    data = request.get_json()
    use_case = data.get('use_case', 'dashboard')
    sections = data.get('sections', ['header', 'sidebar', 'main', 'footer'])
    device = data.get('device', 'desktop')

    # Pre-built layout suggestions
    layouts = {
        'dashboard': {
            'name': 'Classic Dashboard Layout',
            'description': 'Left sidebar navigation with top header and main content area',
            'components': [
                {'name': 'Sidebar', 'width': '250px', 'position': 'left', 'collapsible': True},
                {'name': 'Header', 'height': '60px', 'position': 'top'},
                {'name': 'Main Content', 'flex': '1', 'position': 'center'}
            ],
            'css_grid': """/*
Dashboard Layout - CSS Grid
---------------------------------------------- */
.dashboard-grid {
    display: grid;
    grid-template-columns: 250px 1fr;
    grid-template-rows: 60px 1fr;
    grid-template-areas:
        "header header"
        "sidebar main";
    min-height: 100vh;
}

.dashboard-header {
    grid-area: header;
    position: sticky;
    top: 0;
    z-index: 100;
}

.dashboard-sidebar {
    grid-area: sidebar;
    position: sticky;
    top: 60px;
    height: calc(100vh - 60px);
    overflow-y: auto;
}

.dashboard-main {
    grid-area: main;
    padding: 2rem;
    overflow-y: auto;
}

/* Responsive Breakpoints */
@media (max-width: 992px) {
    .dashboard-grid {
        grid-template-columns: 1fr;
        grid-template-areas:
            "header"
            "main"
            "sidebar";
    }

    .dashboard-sidebar {
        position: static;
        height: auto;
    }
}

@media (max-width: 768px) {
    .dashboard-grid {
        grid-template-areas:
            "header"
            "main";
    }

    .dashboard-sidebar {
        display: none;
    }
}""",
            'responsive_breakpoints': {
                'desktop': '> 992px',
                'tablet': '768px - 992px',
                'mobile': '< 768px'
            }
        },
        'e-commerce': {
            'name': 'E-commerce Layout',
            'description': 'Hero section followed by product grid and cart sidebar',
            'components': [
                {'name': 'Header', 'position': 'top', 'fixed': True},
                {'name': 'Hero Banner', 'height': '400px', 'position': 'below-header'},
                {'name': 'Product Grid', 'columns': 'auto-fit', 'gap': '1rem'},
                {'name': 'Shopping Cart', 'position': 'right', 'width': '300px'},
                {'name': 'Footer', 'position': 'bottom'}
            ],
            'css_grid': """/*
E-commerce Layout
---------------------------------------------- */
.ecommerce-layout {
    display: grid;
    grid-template-columns: 1fr 300px;
    grid-template-rows: auto auto 1fr auto;
    grid-template-areas:
        "header header header"
        "hero hero hero"
        "products products cart"
        "footer footer footer";
    gap: 2rem;
}

.ecommerce-header {
    grid-area: header;
    position: sticky;
    top: 0;
}

.ecommerce-hero {
    grid-area: hero;
    min-height: 400px;
}

.ecommerce-products {
    grid-area: products;
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
    gap: 1rem;
}

.ecommerce-cart {
    grid-area: cart;
    position: sticky;
    top: 80px;
    height: fit-content;
}

.ecommerce-footer {
    grid-area: footer;
}

/* Mobile Layout */
@media (max-width: 768px) {
    .ecommerce-layout {
        grid-template-columns: 1fr;
        grid-template-areas:
            "header"
            "hero"
            "products"
            "cart"
            "footer";
    }

    .ecommerce-cart {
        position: static;
    }
}""",
            'responsive_breakpoints': {
                'desktop': '> 992px',
                'tablet': '768px - 992px',
                'mobile': '< 768px'
            }
        },
        'blog': {
            'name': 'Blog Layout',
            'description': 'Single column with sidebar for navigation and related posts',
            'components': [
                {'name': 'Header', 'position': 'top'},
                {'name': 'Blog Content', 'width': '65%', 'position': 'left'},
                {'name': 'Sidebar', 'width': '30%', 'position': 'right'},
                {'name': 'Footer', 'position': 'bottom'}
            ],
            'css_grid': """/*
Blog Layout
---------------------------------------------- */
.blog-layout {
    display: grid;
    grid-template-columns: 65% 30%;
    grid-template-rows: auto 1fr auto;
    grid-template-areas:
        "header header"
        "content sidebar"
        "footer footer";
    gap: 2rem;
    max-width: 1200px;
    margin: 0 auto;
}

.blog-header {
    grid-area: header;
}

.blog-content {
    grid-area: content;
}

.blog-sidebar {
    grid-area: sidebar;
}

.blog-footer {
    grid-area: footer;
}

/* Mobile Layout */
@media (max-width: 768px) {
    .blog-layout {
        grid-template-columns: 1fr;
        grid-template-areas:
            "header"
            "content"
            "sidebar"
            "footer";
    }
}""",
            'responsive_breakpoints': {
                'desktop': '> 768px',
                'mobile': '< 768px'
            }
        },
        'portfolio': {
            'name': 'Portfolio Layout',
            'description': 'Modern grid-based layout with project cards and modal details',
            'components': [
                {'name': 'Hero Section', 'height': '80vh', 'position': 'top'},
                {'name': 'Project Grid', 'columns': 'auto-fit', 'min_width': '300px'},
                {'name': 'About Section', 'position': 'below-grid'},
                {'name': 'Contact Form', 'position': 'bottom'}
            ],
            'css_grid': """/*
Portfolio Layout
---------------------------------------------- */
.portfolio-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    gap: 2rem;
    padding: 2rem;
}

.project-card {
    display: flex;
    flex-direction: column;
    border-radius: 12px;
    overflow: hidden;
    transition: transform 0.3s ease;
}

.project-card:hover {
    transform: translateY(-8px);
}

/* Mobile Layout */
@media (max-width: 768px) {
    .portfolio-grid {
        grid-template-columns: 1fr;
    }
}""",
            'responsive_breakpoints': {
                'desktop': '> 768px',
                'mobile': '< 768px'
            }
        },
        'admin': {
            'name': 'Admin Panel Layout',
            'description': 'Data tables with sidebar navigation and action bar',
            'components': [
                {'name': 'Sidebar', 'width': '200px', 'position': 'left'},
                {'name': 'Top Bar', 'height': '50px', 'position': 'top'},
                {'name': 'Content Area', 'flex': '1'},
                {'name': 'Action Bar', 'height': '40px', 'position': 'above-content'}
            ],
            'css_grid': """/*
Admin Panel Layout
---------------------------------------------- */
.admin-layout {
    display: grid;
    grid-template-columns: 200px 1fr;
    grid-template-rows: 50px 1fr;
    grid-template-areas:
        "sidebar header"
        "sidebar content";
    min-height: 100vh;
}

.admin-sidebar {
    grid-area: sidebar;
    background: #1e293b;
    color: white;
}

.admin-header {
    grid-area: header;
    background: #374151;
    color: white;
}

.admin-content {
    grid-area: content;
    padding: 1.5rem;
}

/* Mobile Layout */
@media (max-width: 768px) {
    .admin-layout {
        grid-template-columns: 1fr;
        grid-template-areas:
            "header"
            "content"
            "sidebar";
    }

    .admin-sidebar {
        display: none;
    }
}""",
            'responsive_breakpoints': {
                'desktop': '> 768px',
                'mobile': '< 768px'
            }
        }
    }

    layout = layouts.get(use_case, layouts['dashboard'])

    # Generate alternative layouts
    alternatives = [l for key, l in layouts.items() if key != use_case][:2]

    return jsonify({
        'layout': layout,
        'alternatives': alternatives
    })


# ============================================
# QUICK WINS: Streaming Preview
# ============================================

@ui_generator_bp.route('/generate/stream', methods=['POST'])
@jwt_required()
def generate_ui_stream():
    """
    Stream UI code generation with real-time preview

    Request Body:
    {
        "description": "...",
        "framework": "react"
    }

    SSE Events:
    - chunk: Partial code generation
    - progress: Generation progress percentage
    - completed: Generation finished
    - error: Generation error
    """
    data = request.get_json()
    description = data.get('description')
    framework = data.get('framework', 'react')
    groq_api_key = data.get('groq_api_key')

    if not groq_api_key:
        return jsonify({'error': 'Groq API key is required'}), 400

    def generate():
        try:
            response = requests.post(GROQ_API_URL, headers={
                'Authorization': f'Bearer {groq_api_key}',
                'Content-Type': 'application/json'
            }, json={
                'model': 'llama-3.3-70b-versatile',
                'messages': [
                    {'role': 'system', 'content': f'You are a {framework} component generator. Generate clean, production-ready code.'},
                    {'role': 'user', 'content': description}
                ],
                'stream': True,
                'temperature': 0.3
            }, timeout=30, stream=True)

            accumulated_code = ''

            for line in response.iter_lines():
                if line:
                    try:
                        line_str = line.decode('utf-8') if isinstance(line, bytes) else line
                        if line_str.startswith('data: '):
                            data = json.loads(line_str[6:])
                            if 'choices' in data and data['choices']:
                                delta = data['choices'][0].get('delta', {})
                                if 'content' in delta:
                                    chunk = delta['content']
                                    accumulated_code += chunk
                                    yield send_sse_event('chunk', {
                                        'code': chunk,
                                        'accumulated': accumulated_code
                                    })
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue

            # Send completion event
            yield send_sse_event('completed', {
                'code': accumulated_code,
                'status': 'done'
            })

        except requests.exceptions.RequestException as e:
            yield send_sse_event('error', {'message': f'Groq API error: {str(e)}'})
        except Exception as e:
            yield send_sse_event('error', {'message': str(e)})

    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no'
        }
    )


# ============================================
# QUICK WINS: History
# ============================================

@ui_generator_bp.route('/history', methods=['GET'])
@jwt_required()
def get_generation_history():
    """
    Get user's UI generation history

    Query Params:
    - type: Filter by type (component, palette, layout, etc.)
    - limit: Number of results (default: 20)

    Response:
    {
        "generations": [...]
    }
    """
    user_id = get_jwt_identity()
    generation_type = request.args.get('type')
    limit = int(request.args.get('limit', 20))

    from utils.mongodb_utils import get_ui_generations_collection, get_color_palettes_collection
    from bson import ObjectId

    generations = []

    # Get component generations
    if not generation_type or generation_type == 'component':
        comp_collection = get_ui_generations_collection()
        comp_docs = list(comp_collection.find({
            'user_id': ObjectId(user_id) if isinstance(user_id, str) else user_id
        }).sort('created_at', -1).limit(limit))

        for doc in comp_docs:
            generations.append({
                'id': str(doc['_id']),
                'type': 'component',
                'description': doc.get('description'),
                'framework': doc.get('framework'),
                'created_at': doc['created_at'].isoformat()
            })

    # Get palette generations
    if not generation_type or generation_type == 'palette':
        palette_collection = get_color_palettes_collection()
        palette_docs = list(palette_collection.find({
            'user_id': ObjectId(user_id) if isinstance(user_id, str) else user_id
        }).sort('created_at', -1).limit(limit))

        for doc in palette_docs:
            generations.append({
                'id': str(doc['_id']),
                'type': 'palette',
                'description': doc.get('description'),
                'colors': doc.get('colors'),
                'created_at': doc['created_at'].isoformat()
            })

    # Sort by date
    generations.sort(key=lambda x: x['created_at'], reverse=True)

    return jsonify({'generations': generations[:limit]})
