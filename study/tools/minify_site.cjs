const fs = require('node:fs');
const path = require('node:path');
const esbuild = require('esbuild');
const { minify } = require('html-minifier-terser');

async function main() {
  for (const file of process.argv.slice(2)) {
    const source = fs.readFileSync(file, 'utf8');
    const extension = path.extname(file);
    let result;
    if (extension === '.js') {
      result = esbuild.transformSync(source, { minify: true, target: 'es2018', charset: 'utf8' }).code;
    } else if (extension === '.css') {
      result = esbuild.transformSync(source, { loader: 'css', minify: true }).code;
    } else if (extension === '.html') {
      result = await minify(source, {
        collapseWhitespace: true,
        removeComments: true,
        removeRedundantAttributes: true,
        minifyCSS: true,
        minifyJS: true,
      });
    } else {
      throw new Error(`Unsupported file: ${file}`);
    }
    fs.writeFileSync(file, result);
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
