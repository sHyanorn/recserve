<?php
/**
 * Plugin Name: recserve shelf
 * Description: The shortcode [recserve_shelf] shows a row of products that recserve recommends. Each paid order goes to recserve.
 * Version: 0.6.1
 * Plugin URI: https://github.com/sHyanorn/recserve/blob/main/docs/SHELF-WOOCOMMERCE.md
 * Requires Plugins: woocommerce
 * Requires PHP: 7.4
 * License: MIT
 */

defined('ABSPATH') || exit;

if (!function_exists('recserve_post')) : // In plugins/ and in mu-plugins/ at once it is read twice, and PHP ends at a function that it has.

// The gateway's address, as this server reaches it.
define('RECSERVE_GATEWAY', 'http://localhost:8080');

// The gateway's answer, or why there is none as its 'error'. WordPress takes no limit below a second. If the gateway asks for a token, wp-config.php defines
// it as RECSERVE_TOKEN, also as a file with a line end behind it. No redirection is followed, since the token would go to the other host too.
function recserve_post($path, $body) {
	$headers = ['Content-Type' => 'application/json'] + (defined('RECSERVE_TOKEN') ? ['Authorization' => 'Bearer ' . trim(RECSERVE_TOKEN)] : []);
	$got = wp_remote_post(rtrim(RECSERVE_GATEWAY, '/') . $path, ['timeout' => 1, 'redirection' => 0, 'headers' => $headers, 'body' => wp_json_encode($body)]);
	return is_wp_error($got) ? ['error' => $got->get_error_message()] : (array) json_decode(wp_remote_retrieve_body($got), true);
}

// The customer's ID as the export has it, or '' for an order without an e-mail address.
function recserve_customer($order) {
	return $order->get_billing_email() ? hash('sha256', strtolower(trim($order->get_billing_email()))) : '';
}

// A category as the export names it, with those above it.
function recserve_category($id) {
	return html_entity_decode(substr(get_term_parents_list($id, 'product_cat', ['separator' => ' > ', 'link' => false]), 0, -3), ENT_QUOTES);
}

// The page holds an empty place, the same for everybody, so that a cache may keep it. The browser then asks for the shelf by POST.
// On the page of a category the shelf is of that category. category="Clothing > Hoodies" names another, and category="" the whole shop.
// On the page of a product the browser says which one it is, and the shelf leaves it out. A visitor without an order sees what goes with it, then what sells best in its category.
// What stands between [recserve_shelf] and [/recserve_shelf] is given back, or two reviews could hide those between them.
add_shortcode('recserve_shelf', function ($given, $content = '') {
	if (!function_exists('WC')) { // switched off, and this plugin not with it, as wp-cli does it
		return $content;
	}
	$category = isset($given['category']) ? html_entity_decode($given['category'], ENT_QUOTES) : (is_product_category() ? recserve_category(get_queried_object_id()) : null);
	// WooCommerce's own script keeps the visitor on the page at a click on Add to cart. A block theme's product buttons, which have another, take it out of the head.
	if (get_option('woocommerce_enable_ajax_add_to_cart') === 'yes') {
		add_action('wp_footer', fn() => wp_enqueue_script('wc-add-to-cart'));
	}
	$id = wp_unique_id('recserve-shelf-');
	// A browser keeps a page as it was for its button Back, also after somebody has logged out. So the shelf goes when the page does, one that is on its way
	// too, and is asked for again when the page is back. The address is the page's own, so that a shop in several languages answers in that of the page.
	return '<div id="' . $id . '" class="woocommerce"></div>' . wp_get_inline_script_tag(
		'(() => { let asked = 0; const put = shelf => { document.getElementById("' . $id . '").innerHTML = shelf; }; const ask = () => { const mine = ++asked; '
		. 'fetch("?wc-ajax=recserve_shelf", {method: "POST", body: new URLSearchParams(' . wp_json_encode(['item' => is_product() ? get_queried_object_id() : 0] + (isset($category) ? ['category' => $category] : []), JSON_HEX_TAG) . ')}).then(r => r.ok ? r.text() : "")'
		. '.then(shelf => { if (mine === asked) put(shelf); }); }; '
		. 'addEventListener("pagehide", () => { asked++; put(""); }); addEventListener("pageshow", e => { if (e.persisted) ask(); }); ask(); })();'
	) . $content;
});
// In a page WordPress makes the quotes of a shortcode with > in it curly before it reads the shortcode, so this one is read first, and no other with it.
function recserve_read($html) {
	global $shortcode_tags;
	$all = $shortcode_tags;
	$shortcode_tags = ['recserve_shelf' => $all['recserve_shelf']];
	try {
		return do_shortcode($html);
	} finally {
		$shortcode_tags = $all;
	}
}
// In a template a block already holds what its shortcodes printed, as a review that a visitor wrote. There this one is read only if the block holds nothing else.
add_filter('render_block_core/shortcode', function ($html, $block) {
	return doing_filter('the_content') || preg_match('/^(?:\s*' . get_shortcode_regex(['recserve_shelf']) . ')+\s*$/', $block['innerHTML']) ? recserve_read($html) : $html;
}, 10, 2);
// In a paragraph or in the classic editor, before the blocks are made: here stands what the owner wrote, and nothing of a visitor.
add_filter('the_content', function ($html) {
	return preg_match('/\[recserve_shelf[^\]]*>/', $html) ? recserve_read($html) : $html;
}, 8);

add_action('wc_ajax_recserve_shelf', function () {
	// The address of the last order that the shop has completed. Anybody can write another person's into their account or a new order.
	$orders = is_user_logged_in() ? wc_get_orders(['customer_id' => get_current_user_id(), 'status' => 'completed', 'limit' => 1]) : [];
	$customer = $orders ? recserve_customer($orders[0]) : '';
	$item = (int) filter_input(INPUT_POST, 'item'); // the product of the page; WordPress would take the name product for a request of its own
	$category = filter_input(INPUT_POST, 'category'); // null if the page names none, false if somebody sends a list
	$since = microtime(true);
	$ask = function ($path, $body) use ($item, $since, &$got) {
		// WordPress takes no limit below a second, so what is not asked for within 0.65 is left out, and no shelf waits longer than 1.65.
		if (microtime(true) - $since > 0.65) {
			return [];
		}
		// A gateway that hangs would hold one process of PHP for a second for each shelf. After one that waited in vain nobody asks for 30 seconds. Orders are sent all the same.
		$got = get_transient('recserve_waited');
		if (!$got) {
			$asked = microtime(true);
			// More than a row, since some may be hidden or sold out.
			$got = recserve_post($path, $body + ['k' => 20]);
			if (isset($got['error']) && microtime(true) - $asked > 0.9) {
				set_transient('recserve_waited', $got, 30);
			}
		}
		// The product in the language of the page, by the filter of WPML, which Polylang has too. Without either the ID stays.
		$ids = array_unique(array_map(fn($id) => apply_filters('wpml_object_id', (int) $id, 'product', true), array_column($got['items'] ?? [], 'id')));
		return array_filter(array_map('wc_get_product', array_diff($ids, [$item])), fn($p) => $p && $p->is_visible() && $p->is_in_stock());
	};
	// Without own: what the customer bought would come first and fill the row.
	$list = fn($category) => $ask('/v1/recommend', ['user_id' => $customer ?: 'visitor'] + array_filter(['category' => $category]));
	$row = wc_get_default_products_per_row();
	$beside = $item && $category === null; // the page of a product, which names no category
	$products = $beside && !$customer ? [] : $list($category);
	// There a visitor sees what goes with the product. So does a customer of whom the gateway reads nothing, since few others bought what they did, without what they have.
	if ($beside && (!$customer || isset($got['items']) && !isset($got['coverage']))) {
		$mine = $products;
		$products = $ask('/v1/similar', ['item_id' => (string) $item]);
		if (!isset($got['items'])) { // a product that nobody had bought by the last round
			// Of its categories the one that WooCommerce's breadcrumb shows (D373).
			$terms = wc_get_product_terms($item, 'product_cat', ['orderby' => 'parent', 'order' => 'DESC']);
			$products = $terms ? $list(recserve_category(apply_filters('woocommerce_breadcrumb_main_term', $terms[0], $terms)->term_id)) : [];
			if (count($products) < $row) { // a small category, or one that the bundle does not know
				$products = $list('');
			}
		}
		if ($customer) {
			$products = array_filter($products, fn($p) => !wc_customer_bought_product($orders[0]->get_billing_email(), get_current_user_id(), $p->get_id()));
			$products = count($products) < $row ? $mine : $products;
		}
	}
	if (count($products) >= $row) {
		wc_get_template('single-product/up-sells.php', ['upsells' => array_slice($products, 0, $row)]);
	} elseif (current_user_can('manage_woocommerce')) {
		echo '<p>No shelf. Only managers of the shop see this line. ' . esc_html($got['error'] ?? (isset($got['items']) ? count($products) . ' products to show, and a row has ' . $row
			: 'What answers at ' . RECSERVE_GATEWAY . ' is no recserve gateway')) . '</p>';
	}
});

// A purchase, with the time that the export has. Sent twice it counts once. One with cash on delivery is Processing at once, and paid when the shop completes it.
add_action('woocommerce_order_status_changed', function ($id, $from, $to, $order) {
	$paid = $order->get_payment_method() === 'cod' ? ['completed'] : wc_get_is_paid_statuses();
	if (in_array($to, $paid, true) && !in_array($from, $paid, true) && recserve_customer($order)) {
		recserve_post('/v1/events', ['events' => array_map(fn($item) => [
			'user_id' => recserve_customer($order), 'item_id' => (string) $item->get_product_id(),
			'ts' => $order->get_date_created()->getTimestamp() * 1000, 'kind' => 'purchase',
		], array_values($order->get_items()))]);
	}
}, 10, 4);

endif;
