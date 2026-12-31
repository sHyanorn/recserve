# Renders deploy/recserve-shelf.liquid with Shopify's own parser, for shelf-check.mjs: each line of the input is a JSON object with the
# section's source, its id and what Shopify would give it, and each line of the output is the HTML as a JSON string. The products, the
# card and the filters are stand-ins that hold what docs/DECISIONS.md, D407, takes Shopify to do.
require 'json'
require 'liquid'
require 'openssl'

module Filters
  def json(value) = JSON.generate(value).gsub('<', '\u003c')
  def hmac_sha256(text, key) = OpenSSL::HMAC.hexdigest('SHA256', key, text)
  def asset_url(name) = "/assets/#{name}"
  def stylesheet_tag(url) = "<link href=\"#{url}\" rel=\"stylesheet\">"
end

# all_products, which finds 20 different handles in a page and no more.
class Products < Liquid::Drop
  def initialize(products) = (@products, @asked = products, [])

  def liquid_method_missing(handle)
    @asked |= [handle]
    @products[handle] if @asked.size <= 20
  end
end

# The theme's snippets: Dawn's name for its card is the only one.
class Snippets
  def read_template_file(name)
    raise Liquid::FileSystemError, "Could not find asset snippets/#{name}.liquid" unless name == 'card-product'

    '<b>{{ card_product.handle }}</b>'
  end
end

shopify = Liquid::Environment.build(error_mode: :strict, file_system: Snippets.new) do |e|
  e.register_filter(Filters)
  e.register_tag('schema', Liquid::Raw)
end
$stdout.sync = true
$stdin.each_line do |line|
  given = JSON.parse(line)
  given['vars']['all_products'] = Products.new(given.delete('products'))
  given['vars']['section'] = { 'id' => given['id'], 'settings' => { 'heading' => 'You may also like' } }
  context = Liquid::Context.build(environment: shopify, static_environments: given['vars'])
  puts JSON.generate(Liquid::Template.parse(given['source'], environment: shopify).render(context))
end
