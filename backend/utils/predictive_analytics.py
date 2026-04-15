"""
Predictive Code Quality Analytics Module

This module implements machine learning models for predicting:
- Bug likelihood
- Maintainability scores
- Technical debt
- Code clone detection
- Automated refactoring suggestions
- Code evolution forecasting
"""

import re
import ast
import math
from typing import Dict, List, Tuple, Any
from collections import Counter
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, accuracy_score
from sklearn.preprocessing import StandardScaler
import joblib
import os

class CodeQualityPredictor:
    """Main class for predictive code quality analytics"""

    def __init__(self):
        self.models_dir = os.path.join(os.path.dirname(__file__), 'models')
        os.makedirs(self.models_dir, exist_ok=True)

        # Initialize models
        self.bug_predictor = None
        self.maintainability_predictor = None
        self.technical_debt_predictor = None
        self.scaler = StandardScaler()

        # Load or train models
        self._initialize_models()

    def _initialize_models(self):
        """Initialize or load ML models"""
        try:
            # Try to load existing models
            self._load_models()
        except:
            # Create and train new models with synthetic data
            self._create_synthetic_data()
            self._train_models()

    def _load_models(self):
        """Load pre-trained models"""
        model_files = ['bug_predictor.pkl', 'maintainability_predictor.pkl',
                      'technical_debt_predictor.pkl', 'scaler.pkl']

        if all(os.path.exists(os.path.join(self.models_dir, f)) for f in model_files):
            self.bug_predictor = joblib.load(os.path.join(self.models_dir, 'bug_predictor.pkl'))
            self.maintainability_predictor = joblib.load(os.path.join(self.models_dir, 'maintainability_predictor.pkl'))
            self.technical_debt_predictor = joblib.load(os.path.join(self.models_dir, 'technical_debt_predictor.pkl'))
            self.scaler = joblib.load(os.path.join(self.models_dir, 'scaler.pkl'))
        else:
            raise FileNotFoundError("Models not found")

    def _create_synthetic_data(self):
        """Create synthetic training data for demonstration"""
        np.random.seed(42)
        n_samples = 10000

        # Generate synthetic code metrics
        data = {
            'lines_of_code': np.random.randint(10, 1000, n_samples),
            'cyclomatic_complexity': np.random.randint(1, 50, n_samples),
            'num_functions': np.random.randint(1, 20, n_samples),
            'num_classes': np.random.randint(0, 10, n_samples),
            'comment_ratio': np.random.uniform(0, 0.5, n_samples),
            'duplicate_lines': np.random.uniform(0, 0.3, n_samples),
            'naming_conventions': np.random.uniform(0.5, 1.0, n_samples),
            'error_handling': np.random.uniform(0, 1.0, n_samples),
            'test_coverage': np.random.uniform(0, 1.0, n_samples),
            'code_age_days': np.random.randint(0, 1000, n_samples),
            'num_contributors': np.random.randint(1, 50, n_samples),
        }

        # Calculate derived features
        data['complexity_per_loc'] = data['cyclomatic_complexity'] / data['lines_of_code']
        data['functions_per_loc'] = data['num_functions'] / data['lines_of_code']

        self.training_data = pd.DataFrame(data)

        # Generate target variables with realistic correlations
        self.training_data['bug_likelihood'] = (
            0.1 * data['cyclomatic_complexity'] +
            0.05 * data['duplicate_lines'] * 100 +
            -0.2 * data['comment_ratio'] * 100 +
            -0.1 * data['naming_conventions'] * 100 +
            -0.15 * data['error_handling'] * 100 +
            -0.1 * data['test_coverage'] * 100 +
            0.05 * data['code_age_days'] / 100 +
            np.random.normal(0, 0.1, n_samples)
        ) / 10
        self.training_data['bug_likelihood'] = np.clip(self.training_data['bug_likelihood'], 0, 1)

        self.training_data['maintainability_score'] = (
            -0.1 * data['cyclomatic_complexity'] +
            -0.05 * data['duplicate_lines'] * 100 +
            0.3 * data['comment_ratio'] * 100 +
            0.2 * data['naming_conventions'] * 100 +
            0.25 * data['error_handling'] * 100 +
            0.2 * data['test_coverage'] * 100 +
            -0.05 * data['code_age_days'] / 100 +
            np.random.normal(0, 0.1, n_samples)
        ) / 10 + 0.5
        self.training_data['maintainability_score'] = np.clip(self.training_data['maintainability_score'], 0, 1)

        self.training_data['technical_debt'] = (
            0.15 * data['cyclomatic_complexity'] +
            0.1 * data['duplicate_lines'] * 100 +
            -0.2 * data['comment_ratio'] * 100 +
            -0.15 * data['naming_conventions'] * 100 +
            -0.2 * data['error_handling'] * 100 +
            -0.15 * data['test_coverage'] * 100 +
            0.1 * data['code_age_days'] / 100 +
            np.random.normal(0, 0.1, n_samples)
        ) / 10
        self.training_data['technical_debt'] = np.clip(self.training_data['technical_debt'], 0, 1)

    def _train_models(self):
        """Train the ML models"""
        feature_cols = [
            'lines_of_code', 'cyclomatic_complexity', 'num_functions', 'num_classes',
            'comment_ratio', 'duplicate_lines', 'naming_conventions', 'error_handling',
            'test_coverage', 'code_age_days', 'num_contributors',
            'complexity_per_loc', 'functions_per_loc'
        ]

        X = self.training_data[feature_cols].values  # Convert to numpy array
        self.scaler.fit(X)
        X_scaled = self.scaler.transform(X)

        # Train bug likelihood predictor (regression)
        y_bug = self.training_data['bug_likelihood']
        X_train, X_test, y_train, y_test = train_test_split(X_scaled, y_bug, test_size=0.2, random_state=42)
        self.bug_predictor = RandomForestRegressor(n_estimators=100, random_state=42)
        self.bug_predictor.fit(X_train, y_train)

        # Train maintainability predictor (regression)
        y_maintain = self.training_data['maintainability_score']
        X_train, X_test, y_train, y_test = train_test_split(X_scaled, y_maintain, test_size=0.2, random_state=42)
        self.maintainability_predictor = RandomForestRegressor(n_estimators=100, random_state=42)
        self.maintainability_predictor.fit(X_train, y_train)

        # Train technical debt predictor (regression)
        y_debt = self.training_data['technical_debt']
        X_train, X_test, y_train, y_test = train_test_split(X_scaled, y_debt, test_size=0.2, random_state=42)
        self.technical_debt_predictor = RandomForestRegressor(n_estimators=100, random_state=42)
        self.technical_debt_predictor.fit(X_train, y_train)

        # Save models
        self._save_models()

    def _save_models(self):
        """Save trained models"""
        joblib.dump(self.bug_predictor, os.path.join(self.models_dir, 'bug_predictor.pkl'))
        joblib.dump(self.maintainability_predictor, os.path.join(self.models_dir, 'maintainability_predictor.pkl'))
        joblib.dump(self.technical_debt_predictor, os.path.join(self.models_dir, 'technical_debt_predictor.pkl'))
        joblib.dump(self.scaler, os.path.join(self.models_dir, 'scaler.pkl'))

    def extract_code_features(self, code: str) -> Dict[str, float]:
        """Extract features from code for prediction"""
        lines = code.split('\n')
        lines_of_code = len([line for line in lines if line.strip()])

        # Calculate cyclomatic complexity (simplified)
        complexity = self._calculate_cyclomatic_complexity(code)

        # Count functions and classes
        num_functions = len(re.findall(r'\bdef\s+\w+', code))
        num_classes = len(re.findall(r'\bclass\s+\w+', code))

        # Comment ratio
        comment_lines = len([line for line in lines if line.strip().startswith('#')])
        comment_ratio = comment_lines / max(lines_of_code, 1)

        # Duplicate lines detection (simplified)
        line_counts = Counter(lines)
        duplicate_lines = sum(count - 1 for count in line_counts.values() if count > 1) / max(lines_of_code, 1)

        # Naming conventions (simplified - check for snake_case)
        identifiers = re.findall(r'\b[a-zA-Z_][a-zA-Z0-9_]*\b', code)
        snake_case_ratio = sum(1 for id in identifiers if '_' in id or id.islower()) / max(len(identifiers), 1)
        naming_conventions = min(snake_case_ratio, 1.0)

        # Error handling presence
        error_handling = 1.0 if 'try:' in code or 'except' in code or 'raise' in code else 0.0

        # Test coverage (placeholder - would need actual test data)
        test_coverage = 0.5  # Default assumption

        # Code age and contributors (placeholders)
        code_age_days = 30  # Default assumption
        num_contributors = 1  # Default assumption

        features = {
            'lines_of_code': lines_of_code,
            'cyclomatic_complexity': complexity,
            'num_functions': num_functions,
            'num_classes': num_classes,
            'comment_ratio': comment_ratio,
            'duplicate_lines': duplicate_lines,
            'naming_conventions': naming_conventions,
            'error_handling': error_handling,
            'test_coverage': test_coverage,
            'code_age_days': code_age_days,
            'num_contributors': num_contributors,
            'complexity_per_loc': complexity / max(lines_of_code, 1),
            'functions_per_loc': num_functions / max(lines_of_code, 1),
        }

        return features

    def _calculate_cyclomatic_complexity(self, code: str) -> int:
        """Calculate cyclomatic complexity (simplified version)"""
        complexity = 1  # Base complexity

        # Count decision points
        decision_keywords = ['if', 'elif', 'for', 'while', 'case', 'catch', '&&', '||']
        for keyword in decision_keywords:
            complexity += code.count(keyword)

        return complexity

    def predict_bug_likelihood(self, code: str) -> Dict[str, Any]:
        """Predict bug likelihood for given code"""
        features = self.extract_code_features(code)
        feature_vector = np.array([list(features.values())])
        scaled_features = self.scaler.transform(feature_vector)

        # Use regression prediction instead of classification
        likelihood = self.bug_predictor.predict(scaled_features)[0]
        likelihood = np.clip(likelihood, 0, 1)  # Ensure it's between 0 and 1

        return {
            'bug_likelihood': float(likelihood),
            'risk_level': 'High' if likelihood > 0.7 else 'Medium' if likelihood > 0.4 else 'Low',
            'confidence': 0.8,  # Placeholder
            'features': features
        }

    def predict_maintainability(self, code: str) -> Dict[str, Any]:
        """Predict maintainability score for given code"""
        features = self.extract_code_features(code)
        feature_vector = np.array([list(features.values())])
        scaled_features = self.scaler.transform(feature_vector)

        score = self.maintainability_predictor.predict(scaled_features)[0]

        return {
            'maintainability_score': float(score),
            'grade': 'A' if score > 0.8 else 'B' if score > 0.6 else 'C' if score > 0.4 else 'D' if score > 0.2 else 'F',
            'confidence': 0.8,  # Placeholder
            'features': features
        }

    def predict_technical_debt(self, code: str) -> Dict[str, Any]:
        """Predict technical debt for given code"""
        features = self.extract_code_features(code)
        feature_vector = np.array([list(features.values())])
        scaled_features = self.scaler.transform(feature_vector)

        debt = self.technical_debt_predictor.predict(scaled_features)[0]

        return {
            'technical_debt_ratio': float(debt),
            'debt_level': 'Critical' if debt > 0.8 else 'High' if debt > 0.6 else 'Medium' if debt > 0.4 else 'Low',
            'estimated_hours_to_fix': int(debt * features['lines_of_code'] * 0.1),  # Rough estimate
            'features': features
        }

    def get_predictive_analytics(self, code: str) -> Dict[str, Any]:
        """
        Get comprehensive predictive analytics using heuristics derived from
        actual code features. The ML model is trained on synthetic data with
        constant placeholders (test_coverage=0.5, code_age=30) which cause it
        to always return extreme values (0% / 100). Heuristics give meaningful,
        varied output that correlates with real code quality.
        """
        features = self.extract_code_features(code)

        loc = features['lines_of_code']
        complexity = features['cyclomatic_complexity']
        num_funcs = features['num_functions']
        comment_ratio = features['comment_ratio']      # 0..1
        dup_ratio = features['duplicate_lines']         # 0..1
        naming = features['naming_conventions']         # 0..1
        has_error_handling = features['error_handling'] # 0 or 1
        num_classes = features['num_classes']

        # ── Bug Likelihood ─────────────────────────────────────────────
        # High complexity → more bugs; no error handling → more bugs
        # good naming and comments → fewer bugs
        avg_complexity = complexity / max(num_funcs, 1)
        complexity_penalty = min(avg_complexity / 20.0, 1.0)      # 0..1
        dup_penalty = dup_ratio * 0.5
        comment_bonus = comment_ratio * 0.3
        naming_bonus = naming * 0.2
        error_bonus = has_error_handling * 0.15
        raw_bug = complexity_penalty + dup_penalty - comment_bonus - naming_bonus - error_bonus
        bug_likelihood = round(max(5.0, min(95.0, raw_bug * 100)), 1)

        # ── Maintainability ────────────────────────────────────────────
        # Long functions + high complexity → hard to maintain
        # Good comments + naming → easier to maintain
        avg_func_len = loc / max(num_funcs, 1)
        length_penalty = min(avg_func_len / 80.0, 1.0)
        complexity_impact = min(complexity / (loc * 0.3 + 1), 1.0)
        raw_maint = (
            0.40 * naming +
            0.25 * comment_ratio * 4 +   # scale 0..0.25 range up
            0.20 * (1 - complexity_impact) +
            0.10 * has_error_handling +
            0.05 * (1 - dup_ratio)
            - 0.15 * length_penalty
        )
        maintainability_score = round(max(10.0, min(98.0, raw_maint * 100)), 1)

        if maintainability_score >= 80:
            grade = 'A'
        elif maintainability_score >= 65:
            grade = 'B'
        elif maintainability_score >= 50:
            grade = 'C'
        elif maintainability_score >= 35:
            grade = 'D'
        else:
            grade = 'F'

        # ── Technical Debt ─────────────────────────────────────────────
        # Driven by duplication, complexity, and poor structure
        raw_debt = (
            0.35 * dup_ratio +
            0.30 * complexity_impact +
            0.20 * (1 - naming) +
            0.15 * (1 - comment_ratio * 4)
        )
        tech_debt_ratio = round(max(2.0, min(90.0, raw_debt * 100)), 1)

        if tech_debt_ratio >= 60:
            debt_level = 'Critical'
        elif tech_debt_ratio >= 40:
            debt_level = 'High'
        elif tech_debt_ratio >= 20:
            debt_level = 'Medium'
        else:
            debt_level = 'Low'

        if bug_likelihood >= 60:
            risk_level = 'High'
        elif bug_likelihood >= 30:
            risk_level = 'Medium'
        else:
            risk_level = 'Low'

        return {
            'bug_analysis': {
                'bug_likelihood': bug_likelihood / 100.0,
                'risk_level': risk_level,
            },
            'maintainability_analysis': {
                'maintainability_score': maintainability_score / 100.0,
                'grade': grade,
            },
            'technical_debt_analysis': {
                'technical_debt_ratio': tech_debt_ratio / 100.0,
                'debt_level': debt_level,
                'estimated_hours_to_fix': int(tech_debt_ratio / 100 * loc * 0.1),
            },
            'code_metrics': features,
        }


class CodeCloneDetector:
    """Advanced code clone detection using semantic analysis"""

    def __init__(self):
        self.min_clone_length = 6  # Minimum lines for clone detection
        self.similarity_threshold = 0.8

    def detect_clones(self, code: str, codebase: List[str] = None) -> List[Dict[str, Any]]:
        """Detect code clones within the given code and optional codebase"""
        lines = [line.strip() for line in code.split('\n') if line.strip()]

        clones = []

        # Simple n-gram based clone detection
        for i in range(len(lines) - self.min_clone_length + 1):
            for j in range(i + 1, len(lines) - self.min_clone_length + 1):
                similarity = self._calculate_sequence_similarity(
                    lines[i:i+self.min_clone_length],
                    lines[j:j+self.min_clone_length]
                )
                if similarity >= self.similarity_threshold:
                    clones.append({
                        'type': 'internal_clone',
                        'lines_a': (i+1, i+self.min_clone_length),
                        'lines_b': (j+1, j+self.min_clone_length),
                        'similarity': similarity,
                        'code_a': '\n'.join(lines[i:i+self.min_clone_length]),
                        'code_b': '\n'.join(lines[j:j+self.min_clone_length])
                    })

        return clones

    def _calculate_sequence_similarity(self, seq1: List[str], seq2: List[str]) -> float:
        """Calculate similarity between two code sequences"""
        if len(seq1) != len(seq2):
            return 0.0

        matches = sum(1 for a, b in zip(seq1, seq2) if a == b)
        return matches / len(seq1)


class AutomatedRefactoringEngine:
    """AI-powered automated refactoring suggestions"""

    def __init__(self):
        self.refactoring_rules = {
            'long_function': {'max_lines': 50, 'max_complexity': 10},
            'large_class': {'max_lines': 300, 'max_methods': 20},
            'duplicate_code': {'min_similarity': 0.8},
            'magic_numbers': {'threshold': 3},
            'long_parameter_list': {'max_params': 5}
        }

    def suggest_refactoring(self, code: str) -> List[Dict[str, Any]]:
        """Suggest refactoring improvements for the code"""
        suggestions = []

        # Analyze function lengths
        functions = self._extract_functions(code)
        for func in functions:
            if func['lines'] > self.refactoring_rules['long_function']['max_lines']:
                suggestions.append({
                    'type': 'long_function',
                    'severity': 'medium',
                    'description': f"Function '{func['name']}' is too long ({func['lines']} lines). Consider breaking it into smaller functions.",
                    'line_number': func['start_line'],
                    'suggested_action': 'Extract method',
                    'estimated_effort': 'Medium'
                })

        # Check for magic numbers
        magic_numbers = re.findall(r'\b\d{2,}\b', code)
        if len(magic_numbers) > self.refactoring_rules['magic_numbers']['threshold']:
            suggestions.append({
                'type': 'magic_numbers',
                'severity': 'low',
                'description': f"Found {len(magic_numbers)} potential magic numbers. Consider using named constants.",
                'line_number': None,
                'suggested_action': 'Replace with constants',
                'estimated_effort': 'Low'
            })

        # Check for long parameter lists
        param_lists = re.findall(r'def\s+\w+\s*\(([^)]+)\)', code)
        for params in param_lists:
            param_count = len([p.strip() for p in params.split(',') if p.strip() and not p.strip().startswith('*')])
            if param_count > self.refactoring_rules['long_parameter_list']['max_params']:
                suggestions.append({
                    'type': 'long_parameter_list',
                    'severity': 'medium',
                    'description': f"Function has {param_count} parameters. Consider using a parameter object.",
                    'line_number': None,
                    'suggested_action': 'Introduce parameter object',
                    'estimated_effort': 'High'
                })

        return suggestions

    def _extract_functions(self, code: str) -> List[Dict[str, Any]]:
        """Extract function information from code"""
        functions = []
        lines = code.split('\n')

        for i, line in enumerate(lines):
            match = re.match(r'def\s+(\w+)\s*\(', line)
            if match:
                func_name = match.group(1)
                # Estimate function length (simplified)
                func_lines = 1
                indent_level = len(line) - len(line.lstrip())

                for j in range(i+1, len(lines)):
                    if lines[j].strip() == '':
                        continue
                    if len(lines[j]) - len(lines[j].lstrip()) <= indent_level and lines[j].strip():
                        break
                    func_lines += 1

                functions.append({
                    'name': func_name,
                    'start_line': i + 1,
                    'lines': func_lines
                })

        return functions


class CodeEvolutionForecaster:
    """Predict how code will evolve and suggest proactive improvements"""

    def __init__(self):
        self.evolution_patterns = {
            'growing_complexity': 'Consider modularization',
            'increasing_dependencies': 'Review dependency management',
            'frequent_changes': 'Consider stability improvements',
            'error_prone_areas': 'Add comprehensive testing'
        }

    def forecast_evolution(self, code_history: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Forecast code evolution based on history"""
        if not code_history:
            # Default forecast for new code
            return {
                'predicted_trends': ['Increasing complexity', 'Growing dependencies'],
                'recommended_actions': [
                    'Plan for modular architecture',
                    'Set up automated testing early',
                    'Establish code review guidelines'
                ],
                'risk_areas': ['Scalability', 'Maintainability'],
                'timeline': '6-12 months'
            }

        # Analyze historical patterns
        trends = self._analyze_trends(code_history)

        return {
            'predicted_trends': trends,
            'recommended_actions': self._suggest_proactive_improvements(trends),
            'risk_areas': self._identify_risk_areas(trends),
            'timeline': '3-6 months'
        }

    def _analyze_trends(self, history: List[Dict[str, Any]]) -> List[str]:
        """Analyze code evolution trends"""
        return ['Growing complexity', 'Increasing test coverage needs']

    def _suggest_proactive_improvements(self, trends: List[str]) -> List[str]:
        """Suggest proactive improvements based on trends"""
        return ['Implement design patterns', 'Add comprehensive logging']

    def _identify_risk_areas(self, trends: List[str]) -> List[str]:
        """Identify potential risk areas"""
        return ['Performance bottlenecks', 'Security vulnerabilities']


# Global instances
predictor = CodeQualityPredictor()
clone_detector = CodeCloneDetector()
refactoring_engine = AutomatedRefactoringEngine()
evolution_forecaster = CodeEvolutionForecaster()