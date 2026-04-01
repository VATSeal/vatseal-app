(function($) {
    $.fn.slideDownArrow = function(targetId) {
        var target = $('#' + targetId);

        // Add the slide_down_arrow class to the source element
        this.addClass('slide_down_arrow');

        // Hide the target element
        target.hide();

        // Add a click event listener to the source element
        this.on('click', function() {
            console.log("click");
            // Toggle the open class on the source element
            var source = $(this);
            source.toggleClass('open');

            // Slide down or up the target element based on the open class
            if (source.hasClass('open')) {
                target.slideDown();
            } else {
                target.slideUp();
            }
        });

        return this;
    };
})(jQuery);

console.log("Loaded : slide_down_arrow_custom_plugin.js");
