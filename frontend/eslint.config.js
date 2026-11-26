import js from '@eslint/js';
import globals from 'globals';
import reactHooks from 'eslint-plugin-react-hooks';
import reactRefresh from 'eslint-plugin-react-refresh';

const mocksImportMessage =
  'Моки доступны только через src/api/* — см. docs/ARCHITECTURE.md §4.3.1.';

// ESLint core does not count JSX tags as variable usage. This tiny local rule
// replaces eslint-plugin-react's jsx-uses-vars without adding a dependency.
const jsxUsesVarsPlugin = {
  rules: {
    'jsx-uses-vars': {
      meta: {
        type: 'problem',
        docs: { description: 'Mark variables referenced in JSX as used' },
        schema: [],
      },
      create(context) {
        return {
          JSXOpeningElement(node) {
            let nameNode = node.name;
            while (nameNode.type === 'JSXMemberExpression') {
              nameNode = nameNode.object;
            }
            if (nameNode.type === 'JSXIdentifier') {
              context.sourceCode.markVariableAsUsed(nameNode.name, nameNode);
            }
          },
        };
      },
    },
  },
};

export default [
  { ignores: ['dist', 'node_modules'] },
  js.configs.recommended,
  {
    files: ['**/*.{js,jsx}'],
    languageOptions: {
      ecmaVersion: 'latest',
      sourceType: 'module',
      globals: { ...globals.browser },
      parserOptions: { ecmaFeatures: { jsx: true } },
    },
    plugins: {
      'react-hooks': reactHooks,
      'react-refresh': reactRefresh,
      'local-jsx': jsxUsesVarsPlugin,
    },
    rules: {
      'local-jsx/jsx-uses-vars': 'error',
      'no-unused-vars': ['error', { argsIgnorePattern: '^_', varsIgnorePattern: '^_' }],
      'react-hooks/rules-of-hooks': 'error',
      'react-hooks/exhaustive-deps': 'error',
      'react-refresh/only-export-components': ['warn', { allowConstantExport: true }],
      'no-restricted-imports': [
        'error',
        {
          patterns: [
            {
              group: ['**/mocks/**', '../mocks/*', './mocks/*'],
              message: mocksImportMessage,
            },
          ],
        },
      ],
    },
  },
  {
    // The API layer is the only place allowed to touch mock modules.
    files: ['src/api/**/*.js', 'src/mocks/**/*.js'],
    rules: { 'no-restricted-imports': 'off' },
  },
  {
    files: ['*.config.js', 'eslint.config.js'],
    languageOptions: { globals: { ...globals.node } },
  },
];
