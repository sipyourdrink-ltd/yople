// Every formatter receives an already masked, validated wire preview.
const literal = JSON.stringify;
const shell = value => "'" + value.replaceAll("'","'\\''") + "'";
function rust(value) {
  const chars = Array.from(value, ch => {
    const code = ch.codePointAt(0);
    if (code < 32 || code === 127) return "\\u{" + code.toString(16) + "}";
    return ['"',"\\"].includes(ch) ? "\\" + ch : ch;
  });
  return '"' + chars.join("") + '"';
}

export function snippet(language, {url, method, headers, body}) {
  const pairs = headers.map(({name,value}) => [name,value]);
  if (language === "curl") {
    const args = ["curl -q --globoff -X " + method + " " + shell(url)];
    for (const [key,value] of pairs) args.push("-H " + shell(key + ": " + value));
    if (body !== undefined) args.push("--data-raw " + shell(body));
    return args.join(" \\\n  ");
  }
  if (language === "javascript") {
    const options = {method, headers:pairs, body, credentials:"omit", redirect:"error", referrerPolicy:"no-referrer"};
    return [
      "// Browser module or Node.js 20+",
      "const response = await fetch(" + literal(url) + ", " + JSON.stringify(options,null,2) + ");",
      "console.log(response.status, await response.text());"
    ].join("\n");
  }
  if (language === "python") {
    const args = [
      literal(method) + ", " + literal(url) + ",",
      "headers=" + literal(Object.fromEntries(pairs)) + ","
    ];
    if (body !== undefined) args.push("data=" + literal(body) + ".encode(\"utf-8\"),");
    return [
      "# Python 3 · python -m pip install requests",
      "import requests", "",
      "with requests.Session() as client:",
      "    client.trust_env = False",
      "    response = client.request(",
      ...args.map(line => "        " + line),
      "        timeout=15, allow_redirects=False,",
      "    )",
      "    print(response.status_code, response.text)"
    ].join("\n");
  }
  if (language === "rust") {
    const lines = [
      "// cargo add reqwest --features blocking",
      "fn main() -> Result<(), reqwest::Error> {",
      "    let client = reqwest::blocking::Client::builder()",
      "        .redirect(reqwest::redirect::Policy::none())",
      "        .timeout(std::time::Duration::from_secs(15))",
      "        .build()?;",
      "    let response = client.request(reqwest::Method::" + method + ", " + rust(url) + ")"
    ];
    for (const [key,value] of pairs) lines.push("        .header(" + rust(key) + ", " + rust(value) + ")");
    if (body !== undefined) lines.push("        .body(" + rust(body) + ")");
    lines.push("        .send()?;", '    println!("{} {}", response.status(), response.text()?);', "    Ok(())","}");
    return lines.join("\n");
  }
  return "";
}
