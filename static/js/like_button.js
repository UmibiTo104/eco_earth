// static/js/like_button.js
document.addEventListener("DOMContentLoaded", function () {
    var likeButtons = document.querySelectorAll('.like-button');

    likeButtons.forEach(function (button) {
        button.addEventListener('click', function () {
            var postId = button.dataset.postId;
            likePost(postId);
        });
    });

    function likePost(postId) {
        fetch('/like/' + postId + '/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: JSON.stringify({})
        })
        .then(response => response.json())
        .then(data => {
            updateLikeButton(postId, data.liked);
            updateLikeCount(postId, data.like_count);
        })
        .catch(error => console.error('Error:', error));
    }

    function updateLikeButton(postId, liked) {
        var button = document.querySelector('.like-button[data-post-id="' + postId + '"]');
        if (liked) {
            button.classList.add('liked');
        } else {
            button.classList.remove('liked');
        }
    }

    function updateLikeCount(postId, likeCount) {
        var countElement = document.querySelector('.like-count[data-post-id="' + postId + '"]');
        countElement.innerText = likeCount;
    }

    // CSRFトークンを取得するための関数
    function getCookie(name) {
        var value = "; " + document.cookie;
        var parts = value.split("; " + name + "=");
        if (parts.length == 2) return parts.pop().split(";").shift();
    }
});
