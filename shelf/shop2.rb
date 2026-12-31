# A made-up Shopify shop: the real liquid gem, and stand-ins for what Shopify adds.
Gem.use_paths(ENV['GEMS'], [ENV['GEMS']])
require 'json'; require 'webrick'; require 'liquid'; require 'cgi'; require 'time'; require 'openssl'
THEME, DATA = ARGV[0], JSON.parse(File.read(ARGV[1])); PORT = ARGV[2].to_i
STATE = {'sold' => [], 'hidden' => [], 'new' => Hash.new { |h, k| h[k] = [] }, 'hits' => Hash.new(0), 'log' => []}
module F
  def hmac_sha256(x, k) = OpenSSL::HMAC.hexdigest('SHA256', k, x)
  def json(x) = JSON.generate(x).gsub('<', '\u003c')
  def asset_url(x) = "/assets/#{x}"
  def stylesheet_tag(x) = "<link href=\"#{x}\" rel=\"stylesheet\" type=\"text/css\" media=\"all\" />"
  def image_url(x, *) = "/img.svg?#{x['src']}"
  def image_tag(x, *) = "<img src=\"#{x}\" class=\"resource-card__image\" loading=\"lazy\" width=\"800\" height=\"800\">"
  def t(k, *) = k.split('.').last.tr('_', ' ')
  def money(x) = format('%s%.2f', @context['cur'], x.to_f / 100)
  def money_with_currency(x) = money(x)
  def standard_event_data(x, *) = '{}'
  def placeholder_svg_tag(x, *) = ''
  def inline_asset_content(x) = ''
  def unit_price_with_measurement(x, *) = ''
end
class Raw < Liquid::Block # {% style %} and its kin
  def render_to_output_buffer(c, out) = out << (@tag_name == 'style' ? "<style>#{super(c, +'')}</style>" : '')
end
class Form < Liquid::Block
  def render_to_output_buffer(c, out) = out << "<form>#{super(c, +'')}</form>"
end
class Schema < Liquid::Raw
  def render_to_output_buffer(_, out) = out
end
class FS
  def read_template_file(n) = (f = "#{THEME}/snippets/#{n}.liquid"; File.exist?(f) ? File.read(f) : raise(Liquid::FileSystemError, "Could not find asset snippets/#{n}.liquid"))
end
ENVI = Liquid::Environment.build { |e| e.register_filter(F); %w[style].each { |t| e.register_tag(t, Raw) }; e.register_tag('form', Form); %w[schema javascript stylesheet].each { |t| e.register_tag(t, Schema) }; e.file_system = FS.new; e.error_mode = :strict }
def product(h, de)
  p = DATA['products'][h] or return nil
  return nil if STATE['hidden'].include?(h)
  id = 7_000_000_000 + DATA['products'].keys.index(h); price = (1000 + id % 97 * 10) * (de ? 0.9 : 1)
  media = {'src' => h, 'width' => 800, 'height' => 800, 'aspect_ratio' => 1.0, 'alt' => p['title']}; media['preview_image'] = media.dup
  v = {'id' => id * 10, 'price' => price, 'available' => !STATE['sold'].include?(h), 'compare_at_price' => nil}
  {'id' => id, 'handle' => h, 'title' => (de ? "DE #{p['title']}" : p['title']), 'url' => "#{de}/products/#{h}", 'available' => !STATE['sold'].include?(h), 'price' => price, 'price_varies' => false,
   'compare_at_price' => nil, 'featured_media' => media, 'featured_image' => media, 'media' => [media], 'variants' => [v], 'selected_or_first_available_variant' => v, 'tags' => p['tags'], 'vendor' => 'V', 'quantity_price_breaks_configured?' => false}
end
class All < Liquid::Drop # 20 different handles for a page, as Shopify's page says
  def initialize(de) = (@de, @seen = de, {})
  def liquid_method_missing(h) = (@seen[h] = 1; @seen.size > 20 ? (STATE['log'] << 'over 20'; nil) : (product(h, @de) || {}))
end
def customer(who, de)
  return nil unless who
  orders = STATE['new'][who] + (DATA['customers'][who] || [])
  {'email' => who, 'id' => 1, 'orders' => orders.first(50).map { |o| o.slice('name', 'created_at', 'financial_status', 'cancelled').merge('line_items' => o['lines'].map { |h| {'product' => product(h, de)} }) }}
end
CSS = if THEME.end_with?('horizon')
  "<style>:root{--narrow-page-width:90rem;--normal-page-width:120rem;--wide-page-width:150rem;--padding-xs:.4rem;--padding-sm:.8rem;--gap-xs:.4rem;--animation-speed-medium:.15s;--animation-timing-fade-in:ease-in}\n" + Dir["#{THEME}/{snippets,blocks,sections}/*.liquid"].map { |f| File.read(f).scan(/{%-? *stylesheet *-?%}(.*?){%-? *endstylesheet/m) }.join("\n") + '</style>'
else
  '<style>:root{--product-card-image-padding:0rem;--product-card-corner-radius:0rem;--product-card-text-alignment:left;--product-card-border-width:0rem;--product-card-border-opacity:.1;--product-card-shadow-opacity:0;--product-card-shadow-visible:0;--product-card-shadow-horizontal-offset:0rem;--product-card-shadow-vertical-offset:.4rem;--product-card-shadow-blur-radius:.5rem;--badge-corner-radius:4rem;--grid-desktop-vertical-spacing:8px;--grid-desktop-horizontal-spacing:8px;--color-badge-foreground:18,18,18;--color-badge-background:255,255,255;--gradient-background:#fff}</style>'
end
SECTION = -> { Liquid::Template.parse(File.read(Dir["#{THEME}/sections/*shel*.liquid"].first), environment: ENVI) }
def section(id, vars)
  heading = vars['de'] ? 'Das könnte dir gefallen' : 'You may also like'
  "<div id=\"shopify-section-#{id}\" class=\"shopify-section section\">#{SECTION.call.render(Liquid::Context.build(environment: ENVI, static_environments: vars.merge('section' => {'id' => id, 'settings' => {'heading' => heading}})))}</div>"
end
srv = WEBrick::HTTPServer.new(Port: PORT, BindAddress: '127.0.0.1', AccessLog: [], Logger: WEBrick::Log.new(File::NULL))
srv.mount_proc('/') do |q, r|
  who = q.cookies.find { |c| c.name == 'who' }&.value; who = CGI.unescape(who) if who
  path, de = q.path, nil
  (de = '/de'; path = path.delete_prefix('/de'); path = '/' if path.empty?) if path == '/de' || path.start_with?('/de/')
  r['cache-control'] = 'private, max-age=0, must-revalidate'; r['content-type'] = 'text/html; charset=utf-8'
  STATE['hits'][q.unparsed_uri.sub(/&q=.*?(bought)?$/, '&q=\1')] += 1
  case path
  when '/login' then r['set-cookie'] = "who=#{CGI.escape(q.query['as'])}; path=/"; r.body = 'in'; next
  when '/logout' then r['set-cookie'] = 'who=; path=/; max-age=0'; r.body = '<a id=x href=/>out</a>'; next
  when '/ctl'
    %w[sold hidden].each { |k| STATE[k] = q.query[k].split(',') if q.query[k] }
    STATE['new'][q.query['who']].unshift({'name' => 'n', 'created_at' => Time.now.strftime('%F %T %z'), 'financial_status' => 'paid', 'cancelled' => false, 'lines' => [q.query['buy']]}) if q.query['buy']
    STATE['hits'].clear if q.query['clear']
    r['content-type'] = 'application/json'; r.body = JSON.generate(STATE); next
  when %r{^/assets/} then r['content-type'] = 'text/css'; f = "#{THEME}#{path}"; File.exist?(f) ? r.body = File.read(f) : r.status = 404; next
  when '/img.svg' then r['content-type'] = 'image/svg+xml'; r.body = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 8 8" width="800" height="800"><rect width="8" height="8" fill="#9bb"/></svg>'; next
  end
  vars = {'de' => de, 'cur' => (de ? '€' : '$'), 'gateway' => nil, 'all_products' => All.new(de), 'customer' => customer(who, de), 'request' => {'page_type' => 'index', 'design_mode' => false}, 'routes' => {'search_url' => "#{de}/search"},
          'settings' => {'card_style' => 'standard', 'card_color_scheme' => 'scheme-1', 'page_width' => 1200, 'badge_position' => 'bottom left'}}
  title = 'Home'
  case path
  when %r{^/products/(.+)$} then vars['product'] = product($1, de) or (r.status = 404; next); vars['request']['page_type'] = 'product'; title = vars['product']['title']
  when %r{^/collections/(.+)$} then vars['collection'] = {'handle' => $1}; vars['request']['page_type'] = 'collection'; title = $1
  when '/search' then vars['request']['page_type'] = 'search'; vars['search'] = {'terms' => (q.query['q'] || '').dup.force_encoding('UTF-8'), 'performed' => true}
  end
  if (id = q.query['section_id'])
    File.exist?("#{THEME}/sections/#{id}.liquid") ? r.body = section(id, vars) : (r.status = 404)
  else
    r.body = "<!doctype html><html><head><meta name=viewport content='width=device-width'><link rel=stylesheet href=/assets/base.css><style>:root{--page-width:120rem;--font-body-scale:1;--font-heading-scale:1;--color-foreground:18,18,18;--color-background:255,255,255;--font-body-family:sans-serif;--font-heading-family:sans-serif} html{font-size:62.5%} body{font-family:sans-serif}</style>" \
             "<script>#{'window.Shopify={designMode:true}' if q.query['design']}</script>#{CSS}</head><body class=\"page-width-normal\"><header>#{who ? "Hello #{who}" : 'Log in'}</header><h1>#{title}</h1><div style='background:#eee;height:#{q.query['above'].to_i}px'>x</div>" +
             section('template--1__recserve_1', vars) + "<p id=foot>foot</p><div style='background:#fdd;height:#{q.query['below'].to_i}px'>x</div></body></html>"
  end
rescue => e
  r.status = 500; r.body = e.full_message(highlight: false); STATE['log'] << e.message
end
trap('TERM') { srv.shutdown }
srv.start
